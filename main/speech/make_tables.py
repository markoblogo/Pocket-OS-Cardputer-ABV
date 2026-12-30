"""Repack Flite LTS and a CMUdict exception list. Run in a scratch directory
containing these inputs. No downloads or Python required by the firmware.
The frequency ranking is used only to select dictionary entries.
"""
import hashlib
from pathlib import Path
import re
import string

def load(name, sha):
    data = Path(name).read_bytes()
    assert hashlib.sha256(data).hexdigest() == sha
    return data.decode()

# https://raw.githubusercontent.com/festvox/flite/master/lang/cmulex/
model = load('cmu_lts_model.c', 'a211a7b28d37041edeae5dd4be983431ef6d3b4c6e2adc84ee05c26f227f8fc9')
header = load('cmu_lts_model.h', 'bf65916623ea4dbcc40ae2782657e265d1d582e19ec513ec8a3ae75700633f1b')
rules = load('cmu_lts_rules.c', '148777abbaeff9c566ee4fd18886f829d0d56c8a751800467aa7e6e0c0fef8bd')
# https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict
lex = load('cmudict.dict', '81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22')
# https://norvig.com/ngrams/count_1w.txt saved as freq
freq = load('freq', '51df159fd3de12b20e403c108f526e96dbd723d9cabdd5f17955cdc16059e690')
names = 'SIL AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW AX B CH D DH F G HH JH K L M N NG P R S SH T TH V W Y Z ZH'.split()
def encode(raw):
    out = []
    for ph in raw.upper().split():
        key = 'AX' if ph == 'AH0' else ph.rstrip('012')
        out.append(names.index(key) | (64 if ph.endswith('1') else 0))
    return out

phones = [([] if p == 'epsilon' else encode(p.replace('-', ' ')))
          for p in re.findall('"([^"]+)"', rules.split('cmu_lts_phone_table')[1].split('NULL')[0])]
states = {s: int(hi,16)*256+int(lo,16) for s,lo,hi in
          re.findall(r'#define (LTS_STATE_\w+) (0x\w+),(0x\w+)', header)}
roots = [states['LTS_STATE_'+ch+'_0'] for ch in string.ascii_lowercase]
nodes = []
for line in model.splitlines():
    if 'LTS_STATE_' in line:
        f, c, yes, no = map(str.strip, line.split(',')[:4])
        nodes.append((int(f), c[1], states[yes], states[no]))
    elif line.strip().startswith('255,'):
        nodes.append((0, int(line.split(',')[1])))
assert len(nodes) > 25000
tree, offsets = [], []
for k, root in enumerate(roots):
    offsets.append(len(tree))
    end = (roots+[len(nodes)])[k+1]
    wide = end-root > 4096
    assert wide == (k in (0,4))
    for node in nodes[root:end]:
        if not node[0]:
            tree.extend(([255]+phones[node[1]]+[0]*4)[:4+wide])
            continue
        f, c, y, n = node
        assert root <= y < end and root <= n < end
        a, b = y-root, n-root
        tree.extend([(f-1)*28+('0#'+string.ascii_lowercase).index(c), a&255, b&255])
        tree.extend([a>>8,b>>8] if wide else [(a>>8) | ((b>>8)<<4)])

def predict(word):
    buf = '000#'+word+'#000'
    out = []
    for i,c in enumerate(word):
        j = roots[ord(c)-97]
        while nodes[j][0]:
            f,ch,y,n = nodes[j]
            j = y if buf[i+f+(f>=4)] == ch else n
        out.extend(phones[nodes[j][1]])
    return out

dictionary = {}
for line in lex.splitlines():
    word, raw = line.split(' ',1)
    if re.fullmatch("[a-z']+",word):
        dictionary[word] = encode(raw.split('#')[0])
for word,raw in {'read':'R IY1 D','live':'L IH1 V','a':'AH0','of':'AH0 V',
                 'cardputer':'K AA1 R D P Y UW1 T ER0','wifi':'W AY1 F AY1',
                 'plaud':'P L AO1 D','esp':'IY1 EH1 S P IY1','sd':'EH1 S D IY1',
                 'usb':'Y UW1 EH1 S B IY1','bluetooth':'B L UW1 T UW2 TH',
                 'offline':'AO1 F L AY2 N','synthesizer':'S IH1 N TH AH0 S AY2 Z ER0'}.items():
    dictionary[word] = encode(raw)
# Spell common device abbreviations even when their spelling resembles a word.
letters = {c: dictionary[c] for c in string.ascii_lowercase}
letters['a'] = encode('EY1')
abbreviations = 'ai os tts pcm gps sd usb pdf cpu esp idf iot lcd led rgb mp txt api abvx pc ui sdcard'.split()
for key in abbreviations:
    dictionary[key] = sum((letters[c] for c in key), [])
dictionary['sdcard'] = dictionary['sd'] + encode('K AA1 R D')
words = abbreviations + """cardputer plaud offline esp sd usb bluetooth wifi synthesizer hello world
zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen
fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy
eighty ninety hundred thousand million billion point percent minus plus and at
welcome pocket voice battery level data reading read live books english quick
brown fox jumps over lazy dog device ready speech synthesis microphone
don't can't won't isn't it's you're we'll they've she's he's i'm i've i'll you'd
doesn't couldn't shouldn't didn't that's what's there's we're aren't
wasn't haven't wouldn't let's they're you'll we've how's""".split()
chosen = {}
size = 0
for word in words + list(string.ascii_lowercase) + [l.split()[0] for l in freq.splitlines()]:
    if word in chosen or word not in dictionary:
        continue
    seq = dictionary[word]
    if word not in words and len(word)>1 and "'" not in word and predict(word)==seq:
        continue
    size += 4+len(word)+len(seq)
    if size > 49000:
        break
    chosen[word] = seq
pool, index = [], []
for word,seq in sorted(chosen.items()):
    index.append(len(pool))
    pool.extend([*word.encode(),0,*seq,0])
assert all(len(p) <= 2 for p in phones)
assert all(0 < len(seq) <= 128 for seq in chosen.values())
assert len(pool) < 65536 and max(tree) <= 255
print(len(tree),len(chosen),len(pool)+2*len(index))
with Path(__file__).with_name('english.inc').open('w') as out:
    print('// Modified Flite and CMUdict data. See NOTICE and make_tables.py.', file=out)
    print('enum Phone : uint8_t { '+', '.join(names)+' };',file=out)
    for name,data,kind in [('roots',offsets,'uint32_t'),('nodes',tree,'uint8_t'),
                           ('entries',index,'uint16_t'),('lexicon',pool,'uint8_t')]:
        print('constexpr '+kind+' '+name+'[] = {', file=out)
        for i in range(0,len(data),32):
            print(','.join(map(str,data[i:i+32]))+',',file=out)
        print('};',file=out)
