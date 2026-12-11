"""Highlights gross loot contribution, never claims net profit or recommends selling."""
def highlight_loot_values(items,amount_key='amount'):
    totals=[]
    for item in items:
        values=[item.get('unit_npc_value'),item.get('unit_market_value')]
        known=[v for v in values if isinstance(v,(int,float))and not isinstance(v,bool)and v>=0]
        totals.append(item.get(amount_key,0)*max(known)if known else None)
    total=sum(v for v in totals if v is not None)
    result=[]
    for item,value in zip(items,totals):
        tags=[t for t in item.get('relevance',[])if t['key']!='loot_value']
        share=value/total*100 if value is not None and total>0 else None
        notable=value is not None and value>0 and (value>=10000 or share is not None and share>=5)
        if notable:tags.append({'key':'loot_value','label':'Destaque de loot','detail':'Valor bruto estimado ≥ 10.000 gp ou ≥ 5% do loot com referência de valor. Não é profit líquido.','source_url':item.get('npc_source_url')or''})
        result.append({**item,'relevance':tags,'is_relevant':bool(tags),'estimated_loot_value':value,'estimated_loot_share':share})
    return result
