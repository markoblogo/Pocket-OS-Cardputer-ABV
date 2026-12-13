"""Bounded read-only FAT16 note extraction from an owned emulator image.

No mounting, device discovery, path extraction, filesystem writes or network.
Only 8.3 PLAUD session files in NOTES are returned to the existing importer.
"""
from pathlib import Path
import re
import struct


def notes_from_image(path):
    with Path(path).open('rb') as image:
        image.seek(0,2);size=image.tell();image.seek(0);boot=image.read(512)
        if len(boot)!=512 or boot[510:]!=b'\x55\xaa':raise ValueError('Invalid virtual FAT boot sector')
        sector=struct.unpack_from('<H',boot,11)[0];cluster=boot[13];reserved=struct.unpack_from('<H',boot,14)[0]
        fats=boot[16];entries=struct.unpack_from('<H',boot,17)[0];total=struct.unpack_from('<H',boot,19)[0] or struct.unpack_from('<I',boot,32)[0]
        fat_sectors=struct.unpack_from('<H',boot,22)[0]
        if sector!=512 or cluster not in (1,2,4,8,16,32,64,128) or not reserved or fats not in (1,2) or not 1<=entries<=4096 or not fat_sectors or total*512>size:
            raise ValueError('Unsupported virtual FAT geometry')
        root_sector=reserved+fats*fat_sectors;data_sector=root_sector+(entries*32+511)//512
        clusters=(total-data_sector)//cluster
        if not 4085<=clusters<65525 or fat_sectors*512<(clusters+2)*2:raise ValueError('Only bounded FAT16 cards are supported')
        def read(at,length):
            if at<0 or at+length>size:raise ValueError('Virtual card bounds')
            image.seek(at);data=image.read(length)
            if len(data)!=length:raise ValueError('Incomplete virtual card')
            return data
        def chain(first,limit):
            result=bytearray();visited=set()
            while first<0xfff8:
                if first<2 or first>=clusters+2 or first in visited or len(result)+cluster*512>limit:raise ValueError('Invalid or oversized FAT chain')
                visited.add(first);result+=read((data_sector+(first-2)*cluster)*512,cluster*512)
                first=struct.unpack('<H',read(reserved*512+first*2,2))[0]
            return bytes(result)
        def directory(data):
            for i in range(0,len(data)-31,32):
                entry=data[i:i+32]
                if not entry[0]:break
                if entry[0]==0xe5 or entry[11]&0x08 or entry[11]==0x0f:continue
                yield entry
        note_entry=next((e for e in directory(read(root_sector*512,entries*32)) if e[:11]==b'NOTES      ' and e[11]&0x10),None)
        if note_entry is None:return {}
        result={}
        for entry in directory(chain(struct.unpack_from('<H',note_entry,26)[0],1024*1024)):
            if entry[11]&0x10:continue
            name=entry[:8].decode('ascii','replace').rstrip()+'.'+entry[8:11].decode('ascii','replace').rstrip()
            length=struct.unpack_from('<I',entry,28)[0]
            if not re.fullmatch(r'P\d{6}\.TXT',name) or not 0<length<=16384:continue
            body=chain(struct.unpack_from('<H',entry,26)[0],16384+cluster*512)[:length]
            if len(body)!=length:raise ValueError('Incomplete virtual note')
            result[name]=body.decode('utf-8')
            if len(result)>128:raise ValueError('Too many virtual notes')
        return result
