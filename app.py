import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from optimizer import load_data,optimize,DIMS,LABELS

st.set_page_config(page_title='Urban Sustainability Optimizer',page_icon='🌿',layout='wide')
st.markdown('''<style>
.block-container{padding-top:2rem;max-width:1450px} [data-testid="stMetric"]{background:#f1f6f2;border:1px solid #dce8df;padding:15px;border-radius:12px;color:#193c2b} [data-testid="stMetricLabel"],[data-testid="stMetricValue"]{color:#193c2b} .eyebrow{color:#488267;letter-spacing:.16em;font-size:.76rem;font-weight:700} </style>''',unsafe_allow_html=True)
zones,actions=load_data()
st.markdown('<div class="eyebrow">CIVIC INTELLIGENCE / OAKVILLE PILOT</div>',unsafe_allow_html=True)
st.title('Urban Sustainability Optimizer')
st.write('Turn a limited municipal budget into a balanced, place-based sustainability investment plan.')
st.warning('Demonstration dataset: neighbourhood names and approximate map positions are illustrative; all risk scores, costs, capacities and impact coefficients are synthetic. Results are scenario estimates, not municipal or scientific forecasts.')
with st.sidebar:
    st.header('Scenario settings')
    budget=st.number_input('Budget (CAD)',0,50000000,5000000,50000)
    st.caption('Adjust relative priorities; weights are normalized internally.')
    weights=[st.slider(l,0,100,v) for l,v in zip(LABELS,[30,25,15,15])]
    ew=st.slider('Social equity',0,100,15)
    floor=st.slider('Minimum share of spending in priority areas (%)',0,100,25)/100
    st.caption('Priority areas have a synthetic equity-need score of 60 or higher.')
    run=st.button('Optimize investment',type='primary',width="stretch")
    st.divider(); st.caption('Method: mixed-integer linear programming · SciPy / HiGHS')
if 'result' not in st.session_state or run:
    if sum(weights)+ew==0:
        st.error('Set at least one priority above zero.'); st.stop()
    try:
        with st.spinner('Solving investment allocation…'):
            st.session_state.result=optimize(zones,actions,budget,weights,ew,floor)
            st.session_state.settings=(budget,tuple(weights),ew,floor)
    except Exception as exc:
        st.error(str(exc)); st.stop()
r=st.session_state.result
active_budget,active_weights,active_ew,active_floor=st.session_state.settings
if st.session_state.settings!=(budget,tuple(weights),ew,floor): st.info('Settings changed. Select Optimize investment to update the results.')
if not r['optimal']: st.info('Solver returned a feasible incumbent within its time limit; global optimality is not certified.')
cols=st.columns(4)
cols[0].metric('Allocated budget',f"${r['spend']:,.0f}")
cols[1].metric('Unallocated',f"${active_budget-r['spend']:,.0f}")
cols[2].metric('Mean risk reduction',f"{r['reduction'].mean():.1f} pts")
cols[3].metric('Priority-area investment',f"{100*r['priority_spend']/r['spend'] if r['spend'] else 0:.1f}%")
t1,t2,t3=st.tabs(['City explorer','Investment plan','Method & data'])
with t1:
    left,right=st.columns([1.35,1])
    with left:
        dimension=st.selectbox('Map layer',LABELS)
        d=LABELS.index(dimension)
        state=st.radio('Scenario',['Before investment','After investment'],horizontal=True)
        mapdata=zones.copy(); mapdata['Risk score']=(r['before'] if state.startswith('Before') else r['after'])[:,d]
        mapdata['Investment']=r['counts']@actions.cost.to_numpy()
        fig=px.scatter_map(mapdata,lat='lat',lon='lon',color='Risk score',hover_name='name',hover_data={'lat':False,'lon':False,'Investment':':,.0f'},color_continuous_scale=['#31966c','#e7c465','#c84946'],range_color=[0,100],zoom=10.5,height=465)
        fig.update_traces(marker={'size':20,'opacity':0.85});fig.update_layout(map_style='open-street-map',margin=dict(l=0,r=0,t=0,b=0),coloraxis_colorbar=dict(title='Risk'))
        st.plotly_chart(fig,width="stretch")
        st.caption('Approximate neighbourhood markers, not official boundaries. Basemap requires internet.')
    with right:
        st.subheader('Environmental outcomes')
        chart=go.Figure(); chart.add_bar(name='Before',x=LABELS,y=r['before'].mean(axis=0),marker_color='#a9b8ae'); chart.add_bar(name='After',x=LABELS,y=r['after'].mean(axis=0),marker_color='#267652')
        chart.update_layout(barmode='group',height=360,yaxis=dict(title='Mean risk (lower is better)',range=[0,100]),margin=dict(l=0,r=0,t=20,b=0),legend=dict(orientation='h',y=1.1))
        st.plotly_chart(chart,width="stretch")
        st.caption('Scores are normalized illustrative risk points, not physical units.')
    st.subheader('Neighbourhood-level changes')
    outcomes=pd.DataFrame({'Neighbourhood':zones.name,'Investment (CAD)':r['counts']@actions.cost.to_numpy()})
    for d,label in enumerate(LABELS): outcomes[label+' reduction']=r['reduction'][:,d].round(2)
    st.dataframe(outcomes,width="stretch",hide_index=True)
with t2:
    st.subheader('Recommended interventions')
    if r['plan'].empty: st.info('No intervention selected under this scenario.')
    else:
        a,b=st.columns(2)
        byaction=r['plan'].groupby('Intervention',as_index=False)['Cost (CAD)'].sum()
        byzone=r['plan'].groupby('Neighbourhood',as_index=False)['Cost (CAD)'].sum().sort_values('Cost (CAD)')
        with a: st.plotly_chart(px.pie(byaction,names='Intervention',values='Cost (CAD)',hole=.55,title='Budget by intervention'),width="stretch")
        with b: st.plotly_chart(px.bar(byzone,x='Cost (CAD)',y='Neighbourhood',orientation='h',title='Budget by neighbourhood',color_discrete_sequence=['#267652']),width="stretch")
    st.dataframe(r['plan'],hide_index=True,width="stretch")
    st.download_button('Export investment plan (CSV)',r['plan'].to_csv(index=False),'investment_plan.csv','text/csv')
    st.caption(f"Solver: {r['status']} | Reported relative gap: {r['gap']}")
with t3:
    st.subheader('How the optimizer works')
    st.write('The solver chooses integer quantities for eight interventions across twelve neighbourhoods. It maximizes weighted environmental risk reductions, with additional value assigned to benefits in higher equity-need areas. Each reduction is capped at its baseline risk. Budget, installation capacity, shared rooftop space, and minimum priority-area spending share are constraints.')
    st.write('This is a weighted multi-objective optimization prototype, not a trained AI model or a calibrated digital twin. No external AI API is required.')
    st.subheader('Demo inputs'); st.dataframe(zones,hide_index=True,width="stretch"); st.dataframe(actions,hide_index=True,width="stretch")
    st.markdown('Potential sources for replacing synthetic inputs: [Oakville maps](https://www.oakville.ca/community-events/maps/), [Statistics Canada](https://www.statcan.gc.ca/), [Earth Engine data catalogue](https://developers.google.com/earth-engine/datasets). These datasets are not integrated in this build.')
