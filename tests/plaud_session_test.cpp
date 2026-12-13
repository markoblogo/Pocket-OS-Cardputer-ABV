#include "plaud_session.h"
#include <cassert>
#include <fstream>
#include <filesystem>
#include <iterator>
#include <string>
#include <sys/stat.h>
#include <unistd.h>
int main(){
 char tmp[]="/tmp/plaud-session-XXXXXX";assert(mkdtemp(tmp));
 plaud::Session s;assert(s.start(1000,"Interview"));assert(s.save(tmp));std::string path=std::string(tmp)+"/"+s.filename;
 assert(s.add(2500,"Check this detail"));assert(s.add(3000,""));assert(s.save(tmp));s.stop(5000);assert(s.save(tmp));
 std::ifstream f(path);std::string text((std::istreambuf_iterator<char>(f)),{});assert(text.find("POCKET_PLAUD_SESSION_V1")==0);assert(text.find("STATE=closed")!=std::string::npos);assert(text.find("1500\tNOTE\tCheck this detail")!=std::string::npos);assert(text.find("2000\tMARK\t")!=std::string::npos);
 // A committed generation survives the rename gap and can be retried.
 assert(std::filesystem::exists(path+".BAK"));
 std::filesystem::remove(path+".BAK");std::filesystem::rename(path,path+".BAK");
 assert(s.save(tmp));assert(!s.dirty);assert(std::filesystem::exists(path));
 plaud::Session other;assert(other.start(9000,"Another"));assert(other.save(tmp));assert(other.filename!=s.filename);
 plaud::Session ram;assert(ram.start(0,"No SD"));assert(!ram.save(""));assert(ram.dirty);assert(ram.add(900,"Retained"));assert(ram.entries.size()==1);ram.stop(1000);assert(ram.save(tmp));assert(!ram.dirty);
 std::ofstream(path)<<"external change";assert(!s.save(tmp));assert(s.error=="SESSION FILE CHANGED");
 for (const auto& item : std::filesystem::directory_iterator(tmp)) { std::filesystem::remove(item.path()); }
 assert(rmdir(tmp)==0);
}
