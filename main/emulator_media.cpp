// Desktop-only block transport. FatFs and the Reader still execute in the guest.
#include "emulator_media.h"
#ifdef POCKET_EMULATOR_MEDIA
#include <cstdint>
#include <cstring>
#include <esp_vfs_fat.h>
#include <diskio_impl.h>
#include <ff.h>
#include <esp_log.h>
namespace emulator_media {
static volatile uint32_t* const regs=reinterpret_cast<volatile uint32_t*>(0x600f0000);
static FATFS* filesystem=nullptr;
static DSTATUS status(BYTE){return regs[0]==0x504f434b?0:STA_NODISK;}
static DRESULT read(BYTE,BYTE* data,DWORD sector,UINT count){
 if(status(0)||!count||sector>=regs[1]||count>regs[1]-sector)return RES_PARERR;
 for(UINT n=0;n<count;n++){regs[2]=sector+n;regs[3]=1;if(regs[4])return RES_ERROR;
  for(unsigned i=0;i<128;i++){uint32_t value=regs[64+i];std::memcpy(data+n*512+i*4,&value,4);}}
 return RES_OK;
}
static DRESULT write(BYTE,const BYTE* data,DWORD sector,UINT count){
 if(status(0)||!count||sector>=regs[1]||count>regs[1]-sector)return RES_PARERR;
 for(UINT n=0;n<count;n++){for(unsigned i=0;i<128;i++){uint32_t value;std::memcpy(&value,data+n*512+i*4,4);regs[64+i]=value;}
  regs[2]=sector+n;regs[3]=2;if(regs[4])return RES_ERROR;}
 return RES_OK;
}
static DRESULT ioctl(BYTE,BYTE command,void* out){
 if(status(0))return RES_NOTRDY;
 switch(command){case CTRL_SYNC:regs[3]=3;return regs[4]?RES_ERROR:RES_OK;
 case GET_SECTOR_COUNT:*static_cast<DWORD*>(out)=regs[1];return RES_OK;
 case GET_SECTOR_SIZE:*static_cast<WORD*>(out)=512;return RES_OK;
 case GET_BLOCK_SIZE:*static_cast<DWORD*>(out)=1;return RES_OK;default:return RES_PARERR;}
}
void play(const char* path){
 const char* filename=std::strrchr(path,'/');filename=filename?filename+1:path;
 char name[64]={};std::strncpy(name,filename,63);
 for(unsigned i=0;i<16;i++){uint32_t value;std::memcpy(&value,name+i*4,4);regs[64+i]=value;}regs[3]=4;
}
void volume(unsigned value){regs[2]=value;regs[3]=5;}
void stop(){regs[3]=6;}
void ui(unsigned screen,unsigned launcher,bool off){regs[5]=screen|(off?0x10000:0);regs[6]=launcher;}
bool mount(const char* path){
 if(filesystem)return true;
 if(status(0))return false;
 BYTE drive; if(ff_diskio_get_drive(&drive)!=ESP_OK||drive!=0)return false;
 const ff_diskio_impl_t driver={status,status,read,write,ioctl};ff_diskio_register(drive,&driver);
 const esp_vfs_fat_conf_t config={path,"0:",16};
 if(esp_vfs_fat_register_cfg(&config,&filesystem)!=ESP_OK){ff_diskio_unregister(drive);return false;}
 const FRESULT result=f_mount(filesystem,"0:",1);
 ESP_LOGI("pocket-media","FAT mount result=%d sectors=%lu",static_cast<int>(result),static_cast<unsigned long>(regs[1]));
 if(result==FR_OK)return true;
 f_mount(nullptr,"0:",0);
 esp_vfs_fat_unregister_path(path);ff_diskio_unregister(drive);filesystem=nullptr;return false;
}
}
#endif
