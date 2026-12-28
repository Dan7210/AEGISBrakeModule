import re
def find_top_symbol(text,name):
    key='\n\t(symbol "%s"'%name
    i=text.find(key)
    if i<0: return None
    i+=1;d=0;j=i;ins=False
    while True:
        c=text[j]
        if c=='"' and text[j-1]!='\\': ins=not ins
        elif not ins:
            if c=='(':d+=1
            elif c==')':
                d-=1
                if d==0:return text[i:j+1]
        j+=1
