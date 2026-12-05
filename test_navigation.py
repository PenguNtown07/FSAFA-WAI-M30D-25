import sys,types,runpy, pandas as pd, numpy as np, os
from pathlib import Path
root=Path(__file__).resolve().parent
class Stop(Exception): pass
class Rerun(Exception): pass
class UI:
 def __enter__(self): return self
 def __exit__(self,*a): pass
 def __getattr__(self,n): return getattr(st,n)
class Fake(types.ModuleType):
 def __init__(self): super().__init__('streamlit'); self.session_state={}; self.sidebar=UI(); self.secrets={}; self.calls=[]; self.click=None; self.input_mode='Company directory'; self.choice=None; self.prompt=None
 def __getattr__(self,n):
  def f(*a,**k):
   self.calls.append((n,a,k))
   if n in ('container','form','spinner','expander','chat_message'): return UI()
   if n=='columns': return [UI() for _ in range(a[0] if isinstance(a[0],int) else len(a[0]))]
   if n=='radio': return self.input_mode if k.get('key')=='choose_mode' else a[1][0]
   if n=='selectbox': return (self.choice or a[1][0]) if a[1] else None
   if n=='button':
    if k.get('key')==self.click and self.click is not None:
     self.click=None
     if k.get('on_click'): k['on_click'](*k.get('args',()))
     return True
    return False
   if n=='chat_input': return self.prompt
   if n=='text_input': return ''
   if n=='form_submit_button': return False
   if n=='stop': raise Stop()
   if n=='rerun': raise Rerun()
  return f
st=Fake();sys.modules['streamlit']=st
fetches=[]
dates=pd.to_datetime(['2025-03-31','2024-03-31'])
class Ticker:
 def __init__(self,s): fetches.append(s);self.info={'longName':'Test Company','sector':'Technology','financialCurrency':'INR','currency':'INR','symbol':s}; self.news=[]
 @property
 def income_stmt(self): return pd.DataFrame([[120,100],[20,18],[40,35],[30,25]],index=['Total Revenue','Net Income','Gross Profit','Operating Income'],columns=dates)
 @property
 def balance_sheet(self): return pd.DataFrame([[100,90],[50,45],[10,9],[100,90],[200,180],[40,35],[20,18]],index=['Current Assets','Current Liabilities','Inventory','Stockholders Equity','Total Assets','Total Debt','Accounts Receivable'],columns=dates)
 @property
 def cash_flow(self): return pd.DataFrame([[21,19]],index=['Operating Cash Flow'],columns=dates)
 def history(self,**k): return pd.DataFrame({'Close':[100,110]},index=dates[::-1])
yf=types.ModuleType('yfinance'); yf.Ticker=Ticker;sys.modules['yfinance']=yf
os.environ['GEMINI_API_KEY']='your_key_here'  # force offline fallback even when a local .env exists
def run():
 st.calls=[]
 try: runpy.run_path(str(root/'app.py'),run_name='__main__')
 except (Stop,Rerun): pass
 return '\n'.join(str(a) for n,a,k in st.calls if n in ['markdown','subheader','caption','info','error','warning'])

def buttons():
 return {k.get('key'): (a, k) for n,a,k in st.calls if n=='button'}
def click(key):
 # Actual Streamlit on_click callbacks run before the next render; emulate this.
 a,k=buttons()[key]
 if k.get('on_click'): k['on_click'](*k.get('args',()))
 else: st.click=key; run()
 return run()
assert 'Look beyond' in run(); assert st.session_state['screen']=='welcome'
assert 'top_home' in buttons() and 'top_choose' in buttons()
assert 'Choose a company' in click('start_research')
content=click('quick_TCS.NS'); assert 'Company snapshot' in content and 'score-hero' in content
assert st.session_state['screen']=='overview' and len(fetches)==1
assert 'snapshot_explore' in buttons() and 'snapshot_score' in buttons() and 'open_fsa' not in buttons()
assert 'refresh_yahoo' in buttons() and buttons()['refresh_yahoo'][1]['use_container_width']
assert buttons()['snapshot_explore'][1]['type']=='primary'
content=click('snapshot_explore'); assert st.session_state['screen']=='explore'
assert all('open_'+r in buttons() for r in ['score','fsa','forensic','ai','news','data'])
assert 'Initial screening result' not in content and len(fetches)==1
for route,expected in [('fsa','Explore a financial trend'),('forensic','Rules-based red-flag checks'),('ai','Suggested questions'),('data','Data coverage'),('news','Company-linked Yahoo Finance headlines'),('score','Financial Integrity Early-Warning Score')]:
 content=click('open_'+route); assert expected in content,(route,content)
 assert all(k in buttons() for k in ['top_home','top_choose','top_snapshot','back_explore','refresh_yahoo'])
 assert 'snapshot_explore' not in buttons() and len(fetches)==1
 click('back_explore')
click('top_snapshot'); assert st.session_state['screen']=='overview'
click('snapshot_score'); assert st.session_state['screen']=='score'
click('refresh_yahoo'); assert len(fetches)==2
click('nav_ai'); st.prompt='What should I investigate?';run();st.prompt=None; assert len(st.session_state['chat_messages'])==2
click('top_home');assert st.session_state['screen']=='welcome'
click('top_snapshot');assert len(st.session_state['chat_messages'])==2
click('top_choose');click('quick_INFY.NS');assert st.session_state['selected_symbol']=='INFY.NS' and st.session_state['chat_messages']==[] and fetches==['TCS.NS','TCS.NS','INFY.NS']
for key in ['income','balance','cashflow']: st.session_state['loaded_data'][key]=pd.DataFrame()
assert 'No annual financial statements returned' in run() and 'top_choose' in buttons()
print('PASS: mocked all screens, prominent actions, separate explorer, home/search/snapshot controls, refresh, company and chat continuity, no-data recovery')
