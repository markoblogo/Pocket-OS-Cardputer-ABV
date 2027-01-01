#include <cstring>
#include "plaud_app.h"
#include <cstdio>
namespace plaud {
static Session session;
static std::string input,status;
static bool discard=false;
static uint32_t tick=0;
void enter(){discard=false;status.clear();}
bool update(uint32_t now){if(session.running&&now/1000!=tick){tick=now/1000;return true;}return false;}
bool handle(Input key,char c,uint32_t now,const char* directory){
 if(key==Input::Back){
  if(session.exists&&(session.running||session.dirty||!input.empty())&&!discard){discard=true;status="BACK AGAIN: DISCARD RAM";return false;}
  if(session.running||session.dirty){session=Session();input.clear();}return true;
 }
 discard=false;
 if(key==Input::Home){
  if(session.running){
   if(!input.empty()){if(!session.add(now,input)){status="NOTE LIMIT: CLEAR INPUT FIRST";return false;}input.clear();}
   session.stop(now);session.save(directory);status=session.dirty?"UNSAVED - ENTER RETRY":"SAVED / IMPORT ON MAC";return false;
  }
  if(session.dirty){status="ENTER RETRY / BACK DISCARD";return false;}
  return true;
 }
 if(key==Input::Ok){
  if(!session.exists||(!session.running&&!session.dirty)) {
   session.start(now,input);input.clear();session.save(directory);status="SESSION ONLY; RECORD ON PLAUD";
  }else if(session.running){
   if(session.add(now,input)){input.clear();session.save(directory);status=session.dirty?"RAM ONLY - RETRY AT END":"NOTE/MARK SAVED";}
   else status="SESSION FULL / GO END";
  }else{session.save(directory);status=session.dirty?session.error:"SAVED / IMPORT ON MAC";}
 }else if(key==Input::Backspace){if(!input.empty())input.pop_back();}
 else if(c>=' '&&c<='~'&&input.size()<(session.running?96u:48u))input.push_back(c);
 return false;
}
void draw(LGFX_Sprite& c,const Palette& p,uint32_t now){
 c.fillScreen(p.background);c.setTextColor(p.foreground,p.background);c.setTextSize(2);c.setCursor(8,7);
 if(session.running){uint32_t seconds=session.elapsed(now)/1000;c.printf("PLAUD %02lu:%02lu",static_cast<unsigned long>(seconds/60),static_cast<unsigned long>(seconds%60));}
 else c.print("PLAUD LINK");
 c.setCursor(6,25);
 if(!session.exists)c.print("SESSION READY");
 else c.printf("%s / %u MARKS",session.dirty?"RAM":"SD",static_cast<unsigned>(session.entries.size()));
 c.setTextColor(p.foreground,p.background);
 const auto& text=input.empty()?session.title:input;
 const char* label=input.empty()?(session.running?"[new note / mark]":session.exists?text.c_str():"Conversation name"):text.c_str();
 const size_t n=std::strlen(label);
 if(n>38)label+=n-38;
 c.setCursor(6,44);c.printf("%.19s",label);
 if(n>19){c.setCursor(6,61);c.printf("%.19s",label+19);}
 c.setTextColor(p.accent,p.background);
 if(!status.empty()){
  size_t split=status.size()>19?status.rfind(' ',19):status.size();
  if(split==std::string::npos || split==0)split=19;
  c.setCursor(6,80);c.printf("%.*s",int(split),status.c_str());
  if(split<status.size()){c.setCursor(6,97);c.printf("%.19s",status.c_str()+split+(status[split]==' '));}
 }
 c.setTextSize(1);c.setTextColor(p.foreground,p.background);c.setCursor(6,115);
 c.print(session.running?"ENTER NOTE/MARK   GO END SESSION":"ENTER START/RETRY   GO BACK");
 c.setCursor(6,125);c.print("RECORD ON PLAUD / NO REMOTE CONTROL");c.pushSprite(0,0);
}
}
