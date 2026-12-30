#include "home_pair.h"
#include "wireless.h"
#include <atomic>
#include <cstdio>
#include <cstring>
#include <esp_https_server.h>
#include <esp_app_desc.h>
#include <esp_ota_ops.h>
#include <esp_random.h>
#include <esp_system.h>
#include <esp_timer.h>
#include <mbedtls/pk.h>
#include <mbedtls/platform_util.h>
#include <mbedtls/sha256.h>
#include <mbedtls/x509_crt.h>

namespace wireless {
Mode mode = Mode::Direct;
char network[33]{}, password[64]{}, fingerprint[13]{}, pin[9]{};
static int failures;
static std::atomic<int> admission{0}; // 0 stopped, 1 accepting, 2 writing
bool closeGate() {
    int idle=1;
    return admission.compare_exchange_strong(idle,0) || idle==0;
}
bool home() { return mode == Mode::Home; }
void clearCredentials() {
    mbedtls_platform_zeroize(password,sizeof(password));
    mbedtls_platform_zeroize(pin,sizeof(pin));
    network[0]=fingerprint[0]=0;
    mode=Mode::Direct;
}
bool edit(char c, bool erase, bool next) {
    const bool ssid=mode==Mode::Network;
    char* field=ssid?network:password;
    size_t n=strlen(field);
    if (next) {
        if (ssid && n) mode=Mode::Password;
        else if (!ssid && n>=8) { mode=Mode::Home; return true; }
    } else if (erase && n) field[n-1]=0;
    else if (c>=32 && c<127 && n<(ssid?32:63)) {
        field[n]=c;
        field[n+1]=0;
    }
    return false;
}
static void hex(char* dest, const unsigned char* src, size_t count) {
    for (size_t i=0;i<count;++i) snprintf(dest+2*i,3,"%02x",src[i]);
}
static int randomBytes(void*, unsigned char* out, size_t n) {
    esp_fill_random(out,n);
    return 0;
}
// The radio is running before this call. One TLS identity per saved pairing, independent of session PIN.
esp_err_t serve(httpd_handle_t* server, httpd_config_t config) {
    admission.store(1);
    if (!home()) return httpd_start(server,&config);
    pairing::Identity identity{};
    bool stored=pairing::load(identity);
    if (!stored) {
        mbedtls_pk_context key;
        mbedtls_pk_init(&key);
        mbedtls_x509write_cert crt;
        mbedtls_x509write_crt_init(&crt);
        unsigned char cert[1024], priv[256], serial[]={1};
        const char* name="CN=Pocket-ADV";
        mbedtls_x509write_crt_set_md_alg(&crt,MBEDTLS_MD_SHA256);
        mbedtls_x509write_crt_set_subject_key(&crt,&key);
        mbedtls_x509write_crt_set_issuer_key(&crt,&key);
        bool ok=mbedtls_pk_setup(&key,mbedtls_pk_info_from_type(MBEDTLS_PK_ECKEY))==0 &&
            mbedtls_ecp_gen_key(MBEDTLS_ECP_DP_SECP256R1,mbedtls_pk_ec(key),randomBytes,nullptr)==0 &&
            mbedtls_x509write_crt_set_subject_name(&crt,name)==0 &&
            mbedtls_x509write_crt_set_issuer_name(&crt,name)==0 &&
            mbedtls_x509write_crt_set_serial_raw(&crt,serial,sizeof(serial))==0 &&
            mbedtls_x509write_crt_set_validity(&crt,"20250101000000","20491231235959")==0;
        int len=ok?mbedtls_x509write_crt_der(&crt,cert,sizeof(cert),randomBytes,nullptr):0;
        int pk=ok?mbedtls_pk_write_key_der(&key,priv,sizeof(priv)):0;
        mbedtls_x509write_crt_free(&crt);
        mbedtls_pk_free(&key);
        if (len>0 && pk>0 && size_t(len)<=sizeof(identity.cert) && size_t(pk)<=sizeof(identity.key)) {
            identity.certSize=len;
            identity.keySize=pk;
            memcpy(identity.cert,cert+sizeof(cert)-len,len);
            memcpy(identity.key,priv+sizeof(priv)-pk,pk);
            stored=pairing::save(identity);
        } else identity.certSize=0;
        mbedtls_platform_zeroize(priv,sizeof(priv));
    }
    unsigned char hash[32];
    esp_err_t result=ESP_FAIL;
    if (identity.certSize && !mbedtls_sha256(identity.cert,identity.certSize,hash,0)) {
        hex(fingerprint,hash,6);
        snprintf(pin,sizeof(pin),"%08u",unsigned(esp_random()%100000000));
        failures=0;
        httpd_ssl_config_t ssl=HTTPD_SSL_CONFIG_DEFAULT();
        ssl.httpd=config;
        ssl.httpd.max_open_sockets=2;
        ssl.httpd.stack_size=12288;
        ssl.servercert=identity.cert;
        ssl.servercert_len=identity.certSize;
        ssl.prvtkey_pem=identity.key;
        ssl.prvtkey_len=identity.keySize;
        result=httpd_ssl_start(server,&ssl);
        if (result==ESP_OK && stored) pairing::begin(hash,identity.token);
    }
    return result;
}
void stop(httpd_handle_t server) {
    if (home()) { httpd_ssl_stop(server); pairing::stop(); }
    else httpd_stop(server);
}
esp_err_t gate(httpd_req_t* req) {
    if (home() && !pairing::trusted(req)) {
        char value[9]{};
        if (failures>=6 || httpd_req_get_hdr_value_str(req,"X-Pocket-Pin",value,sizeof(value))!=ESP_OK ||
            memcmp(value,pin,8)!=0) {
            if (failures<6) ++failures;
            httpd_resp_send_err(req,HTTPD_403_FORBIDDEN,"Pair again");
            return ESP_FAIL;
        }
    }
    return reinterpret_cast<Handler>(req->user_ctx)(req);
}

// Only the main loop mutates flash. HTTP owns each buffer until handing
// it to the main loop, then waits for acknowledgement before reusing it.
enum class Op { Idle, Begin, Write, End, Abort, Ready };
static std::atomic<Op> op{Op::Idle};

static std::atomic<int> percent{0};
static unsigned char chunk[4096];
static size_t length;
static esp_ota_handle_t handle;
static const esp_partition_t* target;
static bool success;
static char expected[65];
static int64_t deadline;
bool receiving() { return admission.load()==2; }
bool staged() { return op.load()==Op::Ready; }
const char* digest() { return expected; }
int progress() { return percent.load(); }
static bool dispatch(Op task) {
    op.store(task);
    while (op.load()==task) vTaskDelay(pdMS_TO_TICKS(10));
    return success;
}
bool work() {
    Op task=op.load();
    if (task==Op::Idle) return false;
    if (task==Op::Ready) {
        if (!receiving() && esp_timer_get_time()>deadline) { cancel(); return true; }
        return false;
    }
    if (task==Op::Begin) {
        target=esp_ota_get_next_update_partition(nullptr);
        success=target && target->size==0x200000 && length<=target->size &&
            esp_ota_begin(target,OTA_WITH_SEQUENTIAL_WRITES,&handle)==ESP_OK;
    } else if (task==Op::Write) {
        success=esp_ota_write(handle,chunk,length)==ESP_OK;
    } else if (task==Op::Abort) {
        esp_ota_abort(handle);
        success=false;
    } else {
        esp_app_desc_t incoming{};
        success=esp_ota_end(handle)==ESP_OK &&
            esp_ota_get_partition_description(target,&incoming)==ESP_OK &&
            !strncmp(incoming.project_name,esp_app_get_description()->project_name,sizeof(incoming.project_name)) &&
            !strncmp(incoming.version,"ADV-OTA1-",9);
        deadline=esp_timer_get_time()+90000000;
    }
    op.store(task==Op::End && success?Op::Ready:Op::Idle);
    return true;
}
esp_err_t receive(httpd_req_t* req) {
    char query[96], sha[65];
    if (staged() || req->content_len<1024 || req->content_len>0x200000 ||
        httpd_req_get_url_query_str(req,query,sizeof(query))!=ESP_OK ||
        httpd_query_key_value(query,"sha256",sha,sizeof(sha))!=ESP_OK ||
        strlen(sha)!=64 || strspn(sha,"0123456789abcdef")!=64) {
        httpd_resp_send_err(req,HTTPD_400_BAD_REQUEST,"Bad OTA request");
        return ESP_FAIL;
    }
    int idle=1;
    if (!admission.compare_exchange_strong(idle,2)) return ESP_FAIL;
    percent.store(0);
    length=req->content_len;
    strcpy(expected,sha);
    mbedtls_sha256_context ctx;
    mbedtls_sha256_init(&ctx);
    bool begun=!mbedtls_sha256_starts(&ctx,0) && dispatch(Op::Begin);
    size_t left=req->content_len;
    int64_t until=esp_timer_get_time()+180000000;
    while (begun && left && esp_timer_get_time()<until) {
        size_t wanted=left<sizeof(chunk)?left:sizeof(chunk);
        int n=httpd_req_recv(req,reinterpret_cast<char*>(chunk),wanted);
        if (n<=0) break;
        length=n;
        if (mbedtls_sha256_update(&ctx,chunk,length) || !dispatch(Op::Write)) break;
        left-=length;
        percent.store(int(100*(req->content_len-left)/req->content_len));
    }
    unsigned char hash[32];
    bool good=begun && !left && !mbedtls_sha256_finish(&ctx,hash);
    mbedtls_sha256_free(&ctx);
    if (good) { hex(sha,hash,32); good=!strcmp(sha,expected); }
    if (begun) good=dispatch(good?Op::End:Op::Abort);
    esp_err_t rc=good?httpd_resp_sendstr(req,"OK STAGED\n"):
        httpd_resp_send_err(req,HTTPD_400_BAD_REQUEST,"OTA cancelled or incompatible");
    admission.store(1);
    return good?rc:ESP_FAIL;
}
bool activate() {
    return staged() && !receiving() && esp_ota_set_boot_partition(target)==ESP_OK;
}
void cancel() { if (staged()) op.store(Op::Idle); }
bool pending() {
    esp_ota_img_states_t state;
    return esp_ota_get_state_partition(esp_ota_get_running_partition(),&state)==ESP_OK &&
        state==ESP_OTA_IMG_PENDING_VERIFY;
}
bool confirm() { return esp_ota_mark_app_valid_cancel_rollback()==ESP_OK; }
void rollback() {
    // Reboot without confirming the trial. The rollback-enabled bootloader
    // invalidates PENDING_VERIFY and selects the last valid image.
    esp_restart();
}
}
