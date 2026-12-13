import sys,struct,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from virtual_card import notes_from_image
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'sd.img';image=bytearray(8192*512);image[510:512]=b'\x55\xaa';struct.pack_into('<H',image,11,512);image[13]=1;struct.pack_into('<H',image,14,1);image[16]=1;struct.pack_into('<H',image,17,512);struct.pack_into('<H',image,19,8192);struct.pack_into('<H',image,22,32)
 struct.pack_into('<HHHH',image,512,0xfff8,0xffff,0xffff,0xffff)
 root=33*512;image[root:root+11]=b'NOTES      ';image[root+11]=16;struct.pack_into('<H',image,root+26,2)
 directory=65*512;image[directory:directory+11]=b'P000001 TXT';image[directory+11]=32;struct.pack_into('<H',image,directory+26,3)
 text=b'POCKET_PLAUD_SESSION_V1\nSTATE=closed\n';struct.pack_into('<I',image,directory+28,len(text));image[66*512:66*512+len(text)]=text;p.write_bytes(image)
 assert notes_from_image(p)=={'P000001.TXT':text.decode()}
 struct.pack_into('<H',image,512+2*2,2);p.write_bytes(image)
 try:notes_from_image(p);raise AssertionError('cycle accepted')
 except ValueError:pass
print('Virtual FAT16 notes: actual content and cyclic-chain rejection PASS')
