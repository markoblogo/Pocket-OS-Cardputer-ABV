#include "plaud_session.h"
#include "persistence.h"
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <sys/stat.h>
#include <unistd.h>
namespace plaud {
static bool readSnapshot(const std::string& path, std::string* out) {
 FILE* f=std::fopen(path.c_str(),"rb");if(!f)return false;
 out->clear();char buffer[512];size_t n=0;bool ok=true;
 while((n=std::fread(buffer,1,sizeof(buffer),f))>0){out->append(buffer,n);if(out->size()>8192){ok=false;break;}}
 if(std::ferror(f))ok=false;
 if(std::fclose(f)!=0)ok=false;
 return ok;
}
bool Session::start(uint32_t now, const std::string& value) {
 if(running) return false;
 title=value.empty()?"PLAUD conversation":value.substr(0,48);
 for(char& c:title) if(c<' '||c>'~') c=' ';
 start_ms=now;duration_ms=0;entries.clear();filename.clear();id.clear();saved_snapshot.clear();error.clear();running=true;exists=true;dirty=true;return true;
}
bool Session::add(uint32_t now,const std::string& text) {
 if(!running||entries.size()>=48||text.size()>96)return false;
 std::string clean=text;for(char& c:clean)if(c<' '||c>'~')c=' ';
 entries.push_back({now-start_ms,clean,clean.empty()});dirty=true;return true;
}
void Session::stop(uint32_t now){if(running){duration_ms=now-start_ms;running=false;dirty=true;}}
std::string Session::serialize() const {
 std::string out="POCKET_PLAUD_SESSION_V1\nSESSION_ID="+id+"\nTITLE="+title+"\nCLOCK=relative_monotonic_ms\nRECORDER_CONTROL=manual_on_plaud\nSTATE="+(running?"open":"closed")+"\nDURATION_MS="+std::to_string(duration_ms)+"\n\n";
 for(const auto& e:entries) out+=std::to_string(e.offset_ms)+(e.marker?"\tMARK\t":"\tNOTE\t")+e.text+"\n";
 return out;
}
bool Session::save(const std::string& directory) {
 if(!exists)return false;
 error.clear();
 struct stat st={};
 if(directory.empty()||stat(directory.c_str(),&st)!=0||!S_ISDIR(st.st_mode)){error="NO SD / RAM ONLY";return false;}
 if(filename.empty()) {
  for(unsigned n=1;n<10000;n++) {
   char name[16];std::snprintf(name,sizeof(name),"P%06u.TXT",n);
   std::string target=directory+"/"+name,pending=target+".pending";
   if(stat(target.c_str(),&st)!=0&&stat(pending.c_str(),&st)!=0&&stat((target+".BAK").c_str(),&st)!=0){filename=name;id=filename.substr(0,filename.size()-4)+"-"+std::to_string(start_ms);break;}
  }
  if(filename.empty()){error="NAMESPACE FULL";return false;}
 }
 std::string target=directory+"/"+filename,pending=target+".pending",body=serialize();
 const std::string backup=target+".BAK";
 if(stat(target.c_str(),&st)!=0&&errno==ENOENT&&stat(backup.c_str(),&st)==0){
  std::string previous;
  if(!readSnapshot(backup,&previous)||previous!=saved_snapshot){error="SESSION FILE CHANGED";return false;}
  if(std::rename(backup.c_str(),target.c_str())!=0){error="SD RECOVERY FAILED";return false;}
 }
 if(stat(target.c_str(),&st)==0) {
  std::string previous;
  if(!readSnapshot(target,&previous)||previous!=saved_snapshot){error="SESSION FILE CHANGED";return false;}
 }
 FILE* f=std::fopen(pending.c_str(),"wb");if(!f){error="SD OPEN FAILED";return false;}
 bool ok=std::fwrite(body.data(),1,body.size(),f)==body.size();
 if(std::fflush(f)!=0)ok=false;
 if(fsync(fileno(f))!=0)ok=false;
 if(std::fclose(f)!=0)ok=false;
 std::string verified;
 if(!ok||!readSnapshot(pending,&verified)||verified!=body){error="SD VERIFY FAILED";return false;}
 if(!abvx::commitStagedFile(target.c_str(),pending.c_str())){error="SD SAVE FAILED";return false;}
 saved_snapshot=body;dirty=false;return true;
}
}
