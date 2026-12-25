"""Finds when each chant line starts, so the page can light it up. Run once after changing a chant (needs openai-whisper)."""
import json,re,difflib,whisper
m=whisper.load_model('base.en'); C=json.load(open('src/course.json')); n=lambda s:re.sub(r"[^a-z']",'',s.lower().replace('’',"'"))
for t in C:
    for c in t['chants']:
        text=' '.join(l[1] for l in c['lines'])
        r=m.transcribe(f"src/audio/{t['slug']}/{c['k']}.mp3",word_timestamps=True,fp16=False,temperature=0,initial_prompt=None if t['slug']=='weather' else text)
        heard=[(n(w['word']),w['start']) for s in r['segments'] for w in s['words'] if n(w['word'])]
        want=[(n(w),i) for i,l in enumerate(c['lines']) for w in l[1].split() if n(w)]
        st={}
        for a,b,k in difflib.SequenceMatcher(None,[w for w,_ in want],[w for w,_ in heard],autojunk=False).get_matching_blocks():
            for j in range(k): st.setdefault(want[a+j][1],heard[b+j][1])
        c['at']=[round(max(0,st.get(i,-1)-.12),2) if i in st else None for i in range(len(c['lines']))]; c['at'][0]=0
        ok=all(x is not None for x in c['at']) and c['at']==sorted(c['at']); print(t['slug'],c['k'],c['at'],'' if ok else '<<< CHECK')
json.dump(C,open('src/course.json','w'),ensure_ascii=False,indent=1)
