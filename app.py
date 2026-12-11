import json, random, time, os
from pathlib import Path
from collections import Counter
import streamlit as st
from openai import OpenAI

st.set_page_config(page_title='CTET BOMB AI', page_icon='📚', layout='wide')
PAPERS={'Paper 1':['CDP','Hindi','English','Maths','EVS'], 'Paper 2 – SST':['CDP','Hindi','English','SST'], 'Paper 2 – Maths & Science':['CDP','Hindi','English','Maths','Science']}
BANK=json.loads(Path(__file__).with_name('questions.json').read_text(encoding='utf-8'))
S=st.session_state
for k,v in {'extra':[], 'history':[], 'exam':None, 'serial':0, 'ai_count':0, 'ai_text':'', 'generated':[]}.items():
    if k not in S: S[k]=v
st.title('📚 CTET BOMB AI')
st.caption('Learn • Practice • Analyse • Achieve | Developed by Mr. Jitender')
page=st.sidebar.radio('Menu',['Home','Mock test','AI Tutor','AI Question Generator','AI Study Planner','Performance'])

def valid(q):
    return isinstance(q,dict) and q.get('subject') in {x for p in PAPERS.values() for x in p} and all(isinstance(q.get(k),str) and q[k].strip() for k in ['question','explanation']) and isinstance(q.get('options'),list) and len(q['options'])==4 and all(isinstance(x,str) and x.strip() for x in q['options']) and len(set(q['options']))==4 and type(q.get('answer')) is int and 0<=q['answer']<4

def finish():
    e=S.exam
    if e['done']: return
    e['done']=True
    stats={}
    for i,q in enumerate(e['questions']):
        a=stats.setdefault(q['subject'],[0,0]); a[1]+=1; a[0]+=e['answers'].get(i)==q['answer']
    score=sum(x[0] for x in stats.values())
    S.history.append({'paper':e['paper'],'score':score,'total':len(e['questions']),'attempted':len(e['answers']),'subjects':stats})

if S.exam and not S.exam['done'] and time.time()>=S.exam['deadline']: finish()

if page=='Home':
    st.header('Welcome to your CTET preparation dashboard')
    a,b,c=st.columns(3); a.metric('Questions available',len(BANK)+len(S.extra)); b.metric('Tests completed',len(S.history)); c.metric('Paper choices',3)
    st.info('Select Mock test from the sidebar. Practice questions need no AI key, but the hosted website needs internet. This is a starter question bank, not official PYQs or a complete syllabus mock.')
    st.write('AI Tutor • Bilingual explanations • Timed practice • Subject analysis')

elif page=='Mock test':
    if S.exam is None:
        paper=st.selectbox('Paper',list(PAPERS)); subject=st.selectbox('Subject',['All subjects']+PAPERS[paper]); pool=[q for q in BANK+S.extra if q['subject'] in PAPERS[paper] and (subject=='All subjects' or q['subject']==subject)]
        st.caption(f'{len(pool)} available questions; maximum 150 per practice test. One minute per question.')
        n=st.number_input('Number of questions',1,max(1,min(150,len(pool))),min(150,max(1,len(pool))))
        if st.button('Start test',disabled=not pool,type='primary'):
            S.serial+=1; S.exam={'paper':paper,'questions':random.sample(pool,int(n)),'answers':{},'review':set(),'index':0,'deadline':time.time()+60*int(n),'done':False}; st.rerun()
    else:
        @st.fragment(run_every=1)
        def exam_view():
            e=S.exam
            if not e['done'] and time.time()>=e['deadline']: finish(); st.rerun()
            if e['done']:
                h=S.history[-1]; st.success('Test completed'); a,b,c=st.columns(3); a.metric('Score',f"{h['score']}/{h['total']}"); b.metric('Incorrect',h['attempted']-h['score']); c.metric('Unattempted',h['total']-h['attempted']); st.write(f"Percentage: {100*h['score']/h['total']:.2f}%")
                for i,q in enumerate(e['questions']):
                    with st.expander(f"Q{i+1}. {q['question']}"):
                        ans=e['answers'].get(i); st.write('Your answer:',q['options'][ans] if ans is not None else 'Not attempted'); st.write('Correct answer:',q['options'][q['answer']]); st.write(q['explanation'])
                if st.button('New test'): S.exam=None; st.rerun()
                return
            left=max(0,int(e['deadline']-time.time()+0.999)); st.subheader(f'Time left: {left//60:02d}:{left%60:02d}')
            i=e['index']; q=e['questions'][i]; st.progress((i+1)/len(e['questions'])); st.write(f"Question {i+1}/{len(e['questions'])} • {q['subject']}"); st.subheader(q['question'])
            key=f"answer_{S.serial}_{i}"
            def save():
                v=S[key]
                if v is None: e['answers'].pop(i,None)
                else: e['answers'][i]=v
            st.radio('Choose answer',range(4),index=e['answers'].get(i),format_func=lambda j:f'{chr(65+j)}. {q["options"][j]}',key=key,on_change=save)
            def clear(): S[key]=None; e['answers'].pop(i,None)
            cols=st.columns(4)
            if cols[0].button('Previous',disabled=i==0): e['index']-=1; st.rerun(scope='fragment')
            cols[1].button('Clear',on_click=clear)
            if cols[2].button('Review / unmark'):
                if i in e['review']: e['review'].remove(i)
                else: e['review'].add(i)
            if cols[3].button('Next',disabled=i==len(e['questions'])-1): e['index']+=1; st.rerun(scope='fragment')
            st.caption(f"Answered: {len(e['answers'])} | Marked: {len(e['review'])}")
            with st.expander('Question palette'):
                for start in range(0,len(e['questions']),5):
                    for j,col in enumerate(st.columns(5),start):
                        if j>=len(e['questions']): break
                        mark='🟣' if j in e['review'] else '🟢' if j in e['answers'] else '⚪'
                        if col.button(f'{mark} {j+1}',key=f'nav_{j}'): e['index']=j; st.rerun(scope='fragment')
            if st.button('Submit test',type='primary'): finish(); st.rerun()
        exam_view()

elif page=='Performance':
    st.header('Performance history')
    if not S.history: st.info('Complete a test first.')
    else:
        st.dataframe([{k:v for k,v in h.items() if k!='subjects'} for h in S.history],use_container_width=True)
        totals={}
        for h in S.history:
            for subject,(correct,total) in h['subjects'].items():
                a=totals.setdefault(subject,[0,0]); a[0]+=correct; a[1]+=total
        st.bar_chart({k:round(100*v[0]/v[1],1) for k,v in totals.items()}); st.write('Priority revision:',min(totals,key=lambda k:totals[k][0]/totals[k][1]))
        st.download_button('Export history',json.dumps(S.history,ensure_ascii=False,indent=2),'history.json','application/json')

else:
    st.header(page)
    st.caption('AI output may contain errors. Verify against official CTET material. Do not enter personal information.')
    key=st.text_input('Your OpenAI API key (not saved to disk)',type='password',key='user_api_key') or os.getenv('OPENAI_API_KEY','')
    # Owner key is deliberately not used from Streamlit secrets by default.
    model=st.text_input('API model',value='gpt-4.1-mini')
    if page=='AI Question Generator':
        subject=st.selectbox('Subject',sorted({x for p in PAPERS.values() for x in p})); count=st.slider('Questions',1,10,5)
        prompt=f'Generate {count} original CTET practice MCQs for {subject}. Return only a JSON array of objects with subject (exactly {subject}), question (Hindi and English where appropriate), options (four distinct strings), answer (zero-based integer), explanation (Hindi and English). No markdown.'
    elif page=='AI Study Planner':
        days=st.slider('Study days',7,60,30); focus=st.text_input('Paper / weak subjects','Paper 2 SST'); prompt=f'Create a {days}-day CTET study plan for {focus}. Recent practice results: {json.dumps(S.history[-5:])}. Explain in Hindi and English.'
    else:
        prompt=st.text_area('Ask your CTET doubt',max_chars=2000)
    if st.button('Generate',disabled=not key or not prompt.strip() or S.ai_count>=10,type='primary'):
        S.ai_count+=1
        try:
            with st.spinner('AI is working...'):
                response=OpenAI(api_key=key,timeout=45,max_retries=0).chat.completions.create(model=model,messages=[{'role':'system','content':'You are a CTET educational tutor. Give accurate, concise bilingual guidance. Do not claim generated questions are official PYQs.'},{'role':'user','content':prompt}],max_completion_tokens=3500)
                output=response.choices[0].message.content or ''
                if page=='AI Question Generator':
                    data=json.loads(output.strip().removeprefix('```json').removesuffix('```').strip()); S.generated=[q for q in data if valid(q) and q['subject']==subject][:count] if isinstance(data,list) else []; st.success(f'{len(S.generated)} valid questions generated.')
                else: S.ai_text=output; S.ai_page=page
        except Exception: st.error('AI request failed. Check API key, billing, model access, internet or response format. No key is shown in errors.')
    st.caption(f'AI requests this session: {S.ai_count}/10. API usage may incur charges.')
    if page=='AI Question Generator' and S.generated:
        for q in S.generated: st.write(q['question']); st.write(q['options']); st.caption(q['explanation'])
        if st.button('Add to session question bank'):
            for q in S.generated:
                if q not in BANK+S.extra: S.extra.append(q)
            st.success('Added for this browser session.')
        st.download_button('Download generated questions',json.dumps(S.generated,ensure_ascii=False,indent=2),'generated_questions.json','application/json')
    elif S.get('ai_page')==page: st.markdown(S.ai_text)
    with st.expander('Import previously downloaded questions'):
        f=st.file_uploader('JSON question bank',type='json')
        if f and st.button('Import'):
            try:
                data=json.load(f); assert isinstance(data,list) and len(data)<=1000
                added=0
                for q in data:
                    if valid(q) and q not in BANK+S.extra: S.extra.append(q); added+=1
                st.success(f'Imported {added} questions for this session.')
            except Exception: st.error('Invalid question bank.')
