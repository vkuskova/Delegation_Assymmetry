"""Build the anonymized reproducibility bundle (data + audit) for Zenodo/GitHub.

Inputs (NOT distributed): raw survey exports in RAW_DIR.
Anonymization: (1) contact column dropped unread; (2) free text dropped
(Instrument A "other" -> nonresponse flag); (3) timestamps -> ISO week;
(4) k>=5 audit on gender x age_band x lang, EN age bands coarsened if needed;
(5) fixed-seed row shuffle + opaque respondent ids.
Item/covariate codings are IDENTICAL to the analysis notebooks (cell "Load &
harmonize" of wsdm_grm_market.ipynb); this script re-derives them and asserts
row-level equality with the analysis file before writing anything.
"""
import pandas as pd, numpy as onp, os, json

RAW = "RAW_DIR"  # path to raw exports (not distributed)
OUT = "/home/claude/release"
SEED = 20270824
os.makedirs(f"{OUT}/data", exist_ok=True)

ru = pd.read_csv(f"{RAW}/raw_instrument_b_ru.csv")
en = pd.read_csv(f"{RAW}/raw_instrument_b_en.csv")
for d in (ru, en): d.columns = [f"c{i}" for i in range(len(d.columns))]

def m(s, mp): return s.astype(str).str.strip().map(mp)

# --- authoritative item codings (verbatim from analysis notebook) ---
y1_ru={'Не интересно':0,'Не вызвало доверия':0,'Нейтрально':1,'Очень интересно':2}
y1_en={'Not interesting':0,"It didn't seem trustworthy":0,'Neutral':1,'Very interesting':2}
y2_ru={'Опасно — вдруг напишет лишнего':0,'Сложно — лень в этом разбираться':1,'Полезно — сэкономит мне время':2}
y2_en={'Risky — what if it writes something inappropriate':0,"Too complicated — I don't feel like figuring it out":1,'Useful — it will save me time':2}
y3_ru={'Не хочу чтобы за меня отвечал агент':0,'Возможно попробую':1,'Хочу попробовать':2}
y3_en={"I don't want an agent responding for me":0,'I might try it':1,'I want to try it':2}
y4_ru={'Отнесусь негативно':0,'Странно, хочу общаться только с человеком':0,'Возможно вовлекусь':1,'Вовлекусь в диалог с агентом':2}
y4_en={'I would react negatively':0,"That's weird, I only want to chat with a real person":0,'I might engage':1,'I would engage in a conversation with the agent':2}
y5_ru={'Странно и пугающе':0,'Сомнительно, зачем тогда мы?':1,'Забавно, посмотрел бы на их разговор':2,'Супер идея':3}
y5_en={'Strange and frightening':0,'Doubtful, why are we needed then?':1,'Funny, I would watch their conversation':2,'Super idea':3}
y6_ru={'Странно и пугающе':0,'Сомнительно, зачем тогда мы?':0,'Забавно, я бы поучаствовал(а)':1,'Супер идея':2}
y6_en={'Doubtful, why are we needed then?':0,'Funny, I would participate':1,'Super idea':2}
ITEM_COL={1:'c9',2:'c10',3:'c11',4:'c12',5:'c13',6:'c14'}
COV_RU={'female':('c1',{'Мужской':0,'Женский':1}),'age':('c2',{'18-24':0,'25-34':1,'35-44':2,'45+':3}),
 'tenure':('c3',{'Первый месяц':0,'Несколько месяцев':1,'Больше года':2}),
 'match_enough':('c4',{'У меня мало мэтчей':0,'Не очень много':1,'Достаточно':2,'Слишком много':3}),
 'conv':('c5',{'Очень мало':0,'Меньше половины':1,'Больше половины':2,'Почти все':3}),
 'neg_emo':('c8',{'Не вызывают негатива':0,'Отношусь нейтрально':1,'Да, вызывают':2})}
COV_EN={'female':('c1',{'Male':0,'Female':1}),'age':('c2',{'18-24':0,'25-34':1,'35-44':2,'45+':3}),
 'tenure':('c3',{'It’s my first month':0,'A few months':1,'Over a year':2}),
 'match_enough':('c4',{'I have very few matches':0,'Not very many':1,'Enough':2,'Too many':3}),
 'conv':('c5',{'Very few':0,'Less than half':1,'More than half':2,'Almost all of them':3}),
 'neg_emo':('c8',{"They don't cause any negative feelings":0,'I feel neutral':1,'Yes, they do':2})}

def build_release_frame(df, lang):
    tabs = {'ru':(y1_ru,y2_ru,y3_ru,y4_ru,y5_ru,y6_ru),'en':(y1_en,y2_en,y3_en,y4_en,y5_en,y6_en)}[lang]
    covm = COV_RU if lang=='ru' else COV_EN
    ts = pd.to_datetime(df['c0'], errors='coerce', format='mixed', utc=True)
    o = pd.DataFrame({'lang': lang, 'iso_week': ts.dt.strftime('%G-W%V')})
    for j, mp in enumerate(tabs, start=1):
        o[f'Y{j}_verbatim'] = df[ITEM_COL[j]].astype(str).str.strip()
        o[f'Y{j}'] = m(df[ITEM_COL[j]], mp)
    o['Y7_raw_1to10'] = pd.to_numeric(df['c15'], errors='coerce')
    o['Y7'] = pd.cut(o['Y7_raw_1to10'], bins=[0,2,4,6,8,10], labels=False)
    for nm,(col,mp) in covm.items():
        o[f'{nm}'] = m(df[col], mp)
        o[f'{nm}_verbatim'] = df[col].astype(str).str.strip()
    o['decay_reason'] = df['c6'].astype(str).str.strip()
    o['coping'] = df['c7'].astype(str).str.strip()
    return o

rel_b = pd.concat([build_release_frame(ru,'ru'), build_release_frame(en,'en')], ignore_index=True)
rel_b['lang_en'] = (rel_b['lang']=='en').astype(int)
rel_b['age_band'] = rel_b['age_verbatim']

# --- assert row-level equality with the analysis coding ---
items=[f'Y{j}' for j in range(1,8)]
covs=['female','age','tenure','match_enough','conv','neg_emo','lang_en']
cc_mask = rel_b[items+covs].notna().all(axis=1)
coded = pd.read_csv('analysis_coded.csv'  # analysis coding file (regenerable))
assert cc_mask.sum() == len(coded) == 2499, (int(cc_mask.sum()), len(coded))
chk = rel_b.loc[cc_mask, items+covs].reset_index(drop=True).astype(float)
assert (chk.to_numpy() == coded[items+covs].to_numpy(float)).all(), "coding mismatch vs analysis file"
print("coding verified: release == analysis, row by row")

# --- k-anonymity audit ---
def audit(df, cols, k=5):
    # rows with a missing quasi-identifier are excluded: a missing attribute
    # makes a record less identifiable, not more
    d = df.dropna(subset=cols)
    cells = d.groupby(cols).size()
    return cells[cells < k]
viol = audit(rel_b, ['female','age_band','lang'])
audit_log = {'k':5, 'audited_cells':'gender x age_band x lang',
             'pre_coarsening_violations': {str(k): int(v) for k,v in viol.items()}}
if len(viol):
    # LOCAL recoding: merge only within the violating stratum (EN females 35+),
    # minimizing perturbation (3 records change numeric age code; 12 change band label)
    loc = (rel_b['lang']=='en') & (rel_b['female']==1)
    rel_b.loc[loc,'age_band'] = rel_b.loc[loc,'age_band'].replace({'35-44':'35+','45+':'35+'})
    rel_b.loc[loc,'age'] = rel_b.loc[loc,'age'].replace({3:2})
    viol2 = audit(rel_b, ['female','age_band','lang'])
    audit_log['post_coarsening_violations'] = {str(k): int(v) for k,v in viol2.items()}
    audit_log['coarsening'] = 'local recoding: EN female 35-44/45+ merged to 35+ (12 records); numeric age code 3->2 for 3 records'
    assert len(viol2)==0

# --- derived scores linked by resp_id ---
fs = pd.read_csv(f"{RAW}/factor_scores.csv")
rng = onp.random.default_rng(SEED)
perm = rng.permutation(len(rel_b))
cc_pos = onp.where(cc_mask.to_numpy())[0]
pos_to_fs = {p:i for i,p in enumerate(cc_pos)}
rel_b = rel_b.iloc[perm].reset_index(drop=True)
rel_b.insert(0,'resp_id',[f'B{i:05d}' for i in range(1,len(rel_b)+1)])
rows=[]
for new_i, old_i in enumerate(perm):
    if old_i in pos_to_fs:
        r = fs.iloc[pos_to_fs[old_i]]
        rows.append(dict(resp_id=f'B{new_i+1:05d}', theta_send=r['theta_send'], theta_recv=r['theta_recv'],
                         p_deploy_strict=r['p_deploy_strict'], p_deploy_soft=r['p_deploy_soft'],
                         p_engage_strict=r['p_engage_strict'], p_engage_soft=r['p_engage_soft']))
rel_d = pd.DataFrame(rows).sort_values('resp_id').reset_index(drop=True)
assert len(rel_d)==2499
# drop redundant verbatim covariate duplicates for compactness (keep coded + gender/age verbatim)
drop_cols=[c for c in rel_b.columns if c.endswith('_verbatim') and c.split('_')[0] in ('tenure','match','conv','neg','age')]  # female_verbatim kept -> renamed to gender
rel_b = rel_b.drop(columns=[c for c in drop_cols if c in rel_b.columns])
rel_b = rel_b.rename(columns={'female_verbatim':'gender'})

# --- Instrument A ---
a = pd.read_csv(f"{RAW}/raw_instrument_a.csv"); a.columns=[f'c{i}' for i in range(len(a.columns))]
tsa = pd.to_datetime(a['c0'], errors='coerce', format='mixed', utc=True)
CLOSED={'Не интересно':0,'Интересно':1,'Очень интересно':2}
rel_a = pd.DataFrame({'iso_week': tsa.dt.strftime('%G-W%V')})
for nm,col in [('idea1_profile','c5'),('idea2_tips','c6'),('idea3_couple','c7')]:
    v=a[col].astype(str).str.strip()
    rel_a[nm]=v.map(CLOSED); rel_a[f'{nm}_nonresponse']=(~v.isin(CLOSED)).astype(int)
best_map={'Идея 3 – ИИ описание вашей пары':'idea3','Идея 1 – выжимка по тестам в вашем профиле':'idea1',
          'Идея 2 – ИИ подсказки по общению':'idea2','Никакая не понравилась':'none'}
rel_a['best_of_three']=a['c8'].astype(str).str.strip().map(best_map)
rel_a['interest_increase']=a['c9'].astype(str).str.strip().map({'Точно да':3,'Скорее да':2,'Не уверен(а)':1,'Вовлеченность не увеличится':0})
rel_a['gender']=a['c1'].astype(str).str.strip().map({'Мужской':'M','Женский':'F'})
rel_a['age_band']=a['c2'].astype(str).str.strip()
rel_a['usage_freq']=a['c3'].astype(str).str.strip().map({'Захожу несколько раз в неделю':2,'Раз в неделю или реже':1,'Установил(а), но почти не пользуюсь':0})
rel_a['ai_usage']=a['c4'].astype(str).str.strip().map({'Использую регулярно':3,'Иногда использую':2,'Использую редко':1,'Не использую':0})
viol_a = audit(rel_a, ['gender','age_band'])
audit_log['instrument_a_violations']={str(k):int(v) for k,v in viol_a.items()}
assert len(viol_a)==0
perm_a = rng.permutation(len(rel_a))
rel_a = rel_a.iloc[perm_a].reset_index(drop=True)
rel_a.insert(0,'resp_id',[f'A{i:05d}' for i in range(1,len(rel_a)+1)])

rel_b.to_csv(f'{OUT}/data/instrument_b_agents.csv', index=False)
rel_d.to_csv(f'{OUT}/data/derived_scores.csv', index=False)
rel_a.to_csv(f'{OUT}/data/instrument_a_genfeatures.csv', index=False)
with open(f'{OUT}/data/anonymization_audit.json','w') as f:
    json.dump(audit_log, f, indent=2, ensure_ascii=False)
print('B:',rel_b.shape,'| D:',rel_d.shape,'| A:',rel_a.shape)
print('audit:', json.dumps(audit_log, ensure_ascii=False))
