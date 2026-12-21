"""Phonetic romanization for timed captions. No online translation."""
import re,unicodedata
TELUGU=re.compile(r'[\u0c00-\u0c7f]')
vowels=dict(zip('అఆఇఈఉఊఋౠఌౡఎఏఐఒఓఔ','a aa i ee u oo ru roo lu loo e e ai o o au'.split()))
marks=dict(zip('ాిీుూృౄౢౣెేైొోౌ','aa i ee u oo ru roo lu loo e e ai o o au'.split()))
marks['్']=''
consonants=dict(zip('కఖగఘఙచఛజఝఞటఠడఢణతథదధనపఫబభమయరఱలళవశషసహఴౘౙౚ',
    'k kh g gh ng ch chh j jh ny t th d dh n th th d dh n p ph b bh m y r r l l v sh sh s h zh ts dz r'.split()))
other=dict(zip('౦౧౨౩౪౫౬౭౮౯','0123456789'))
other.update({'ః':'h','ఁ':'m','ఀ':'m','ఽ':"'",'ఄ':'m','ౝ':'n','౷':'','఼':''})

def _telugu(text):
    if not TELUGU.search(text):return text
    text=unicodedata.normalize('NFC',text)
    result=[]
    for i,c in enumerate(text):
        nxt=text[i+1:i+2]
        if c in consonants:
            stem=consonants[c]
            if c=='త' and nxt=='్':stem='t'
            result.append(stem+('' if nxt in marks else 'a'))
        elif c=='ం':
            result.append('n' if nxt and nxt in 'కఖగఘచఛజఝటఠడఢతథదధ' else 'm')
        elif c in ('\u200c','\u200d') and i and text[i-1]=='్':continue
        else:result.append(marks.get(c,vowels.get(c,other.get(c,c))))
    return ''.join(result)

def display_row(row,enabled=True):
    stamp,line,words=row
    if not enabled:return row
    return stamp,roman(line),tuple((t,roman(s)) for t,s in words)

# Related Indic scripts share positions in Unicode blocks, with a few
# language-specific consonants, matras, final forms and pronunciation rules.
from functools import lru_cache
try:
    from anyascii import anyascii
except ImportError:
    anyascii=lambda s:s

BLOCKS={0x900:'Devanagari',0xb80:'Tamil',0xc00:'Telugu',0xc80:'Kannada',0xd00:'Malayalam'}
SCRIPT=re.compile(r'[\u0900-\u097f\u200c\u200d]+|[\u0b80-\u0bff\u200c\u200d]+|[\u0c00-\u0c7f\u200c\u200d]+|[\u0c80-\u0cff\u200c\u200d]+|[\u0d00-\u0d7f\u200c\u200d]+')
BASES=dict(enumerate('k kh g gh ng ch chh j jh ny t th d dh n t th d dh n n p ph b bh m y r r l l zh v sh sh s h'.split(),0x15))
VOW={5:'a',6:'aa',7:'i',8:'ee',9:'u',10:'oo',11:'ru',12:'lu',13:'e',14:'e',15:'e',16:'ai',17:'o',18:'o',19:'o',20:'au',96:'roo',97:'loo'}
MAT={0x3e:'aa',0x3f:'i',0x40:'ee',0x41:'u',0x42:'oo',0x43:'ru',0x44:'roo',0x45:'e',0x46:'e',0x47:'e',0x48:'ai',0x49:'o',0x4a:'o',0x4b:'o',0x4c:'au',0x4d:'',0x62:'lu',0x63:'loo'}
CHILLU=dict(zip('ൺൻർൽൾൿ','n n r l l k'.split()))
NUKTA={'क':'q','ख':'kh','ग':'gh','ज':'z','ड':'r','ढ':'rh','फ':'f','य':'y'}
HINDI={'की':'ki','ना':'na','का':'ka','को':'ko','तुमसे':'tumse','तुम्हें':'tumhein','तुम्हारे':'tumhare','वाला':'wala','वाली':'wali','हवा':'hawa','गाना':'gaana','जाना':'jaana','मैं':'main','में':'mein','नहीं':'nahin','हूँ':'hoon','हूं':'hoon','हैं':'hain','क्यों':'kyun','वो':'woh','यह':'yeh','वह':'woh','और':'aur','एक':'ek','दिल':'dil','मेरा':'mera','तेरा':'tera','मेरी':'meri','तेरी':'teri','तुम्हारा':'tumhara','मुझे':'mujhe','प्यार':'pyaar','कोई':'koi','तू':'tu','भी':'bhi','ही':'hi','सपना':'sapna','सपने':'sapne','अपना':'apna','अपने':'apne','धड़कन':'dhadkan','दुनिया':'duniya','मोहब्बत':'mohabbat','चाँद':'chaand','चांद':'chaand','रात':'raat','हिन्दी':'hindi','हिंदी':'hindi'}
def indic(word):
    if not word:return word
    base=ord(word[0])&~127
    if base==0xc00:return _telugu(word)
    if base not in BLOCKS:return word
    if base==0x900 and word in HINDI:return HINDI[word]
    out=[]
    ids=[ord(c)-base for c in word]
    for i,(c,k) in enumerate(zip(word,ids)):
        prev=ids[i-1] if i else -1
        nxt=ids[i+1] if i+1<len(ids) else -1
        if c in CHILLU:out.append(CHILLU[c])
        elif base==0xd00 and c=='റ' and i and word[i-1]=='ൻ':out.append('t'+('' if nxt in MAT else 'a'))
        elif k in BASES:
            stem=BASES[k]
            if base==0x900 and nxt==0x3c:stem=NUKTA.get(c,stem)
            if base==0xb80:
                if c=='த':stem='th' if nxt!=0x4d else 't'
                if c=='ச':stem='ch' if prev==0x4d else 's'
                if c=='க' and i>0 and prev!=0x4d and nxt!=0x4d:stem='g'
                if c=='ட' and i and prev!=0x4d and nxt!=0x4d:stem='d'
                if c=='ற' and prev==0x4d and word[i-2:i-1]=='ற':stem='r'
                if c=='த' and prev==0x4d and i>1 and word[i-2]=='ந':stem='dh'
                if c=='ழ':stem='zh'
            if base==0xd00 and c=='റ' and prev==0x4d and word[i-2:i-1]=='ന':stem='t'
            if base==0xd00 and c=='ത':stem='th' if nxt!=0x4d else 't'
            if k==0x19 and nxt==0x4d and i+2<len(ids) and ids[i+2]==0x15:stem='n'
            following=ids[i+2] if nxt==0x3c and i+2<len(ids) else nxt
            implicit=following not in MAT and following!=0x57
            if base==0x900 and i and (nxt==-1 or (nxt==0x3c and i+2==len(ids))):implicit=False
            out.append(stem+('a' if implicit else ''))
        elif k in VOW:out.append(VOW[k])
        elif base==0xd00 and k==0x4d and nxt==-1 and prev in BASES:out.append('u')
        elif k in MAT:out.append(MAT[k])
        elif k in (0,1,2):out.append('n' if base==0x900 or 0x15<=nxt<=0x29 else 'm')
        elif k==3:out.append('h')
        elif k==0x57:out.append('au')
        elif k==0x50:out.append('om')
        elif k in (0x64,0x65):out.append('.')
        elif c in ('\u200d','\u200c') or k in (0x3c,0x55,0x56):continue
        elif c.isdecimal():out.append(str(unicodedata.decimal(c)))
        else:out.append(anyascii(c))
    return ''.join(out)

@lru_cache(2048)
def roman(text):
    if text.isascii():return text
    value=SCRIPT.sub(lambda m:indic(m[0]),unicodedata.normalize('NFC',text))
    # Preserve Latin spelling, punctuation, accents and mixed English words.
    def convert(c):
        if ord(c)<128 or unicodedata.name(c,'').startswith('LATIN') or unicodedata.category(c)[0] in 'PZS':return c
        return anyascii(c)
    return ''.join(convert(c) for c in value)

def font_runs(text,size):
    from art import font
    start=0
    for m in SCRIPT.finditer(text):
        if m.start()>start:yield text[start:m.start()],font(size,True)
        script=BLOCKS.get(ord(m[0][0])&~127)
        yield m[0],local_font(script,size) if script else font(size,True)
        start=m.end()
    if start<len(text):yield text[start:],font(size,True)

@lru_cache(96)
def local_font(script,size):
    from PIL import ImageFont
    from pathlib import Path
    return ImageFont.truetype(str(Path(__file__).with_name('NotoSans'+script+'-Bold.ttf')),size)
