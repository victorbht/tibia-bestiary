import type{ReactNode}from'react';
import{ChevronDown,SlidersHorizontal}from'lucide-react';
export default function FilterDisclosure({count=0,children}:{count?:number;children:ReactNode}){
 return <details className="catalog-more-filters" onKeyDown={event=>{if(event.key==='Escape'&&event.currentTarget.open){event.stopPropagation();event.currentTarget.open=false;event.currentTarget.querySelector('summary')?.focus()}}}><summary title="Mais filtros"><SlidersHorizontal size={16}/><span>Mais filtros</span>{count>0&&<b aria-label={`${count} filtros ativos`}>{count}</b>}<ChevronDown size={14}/></summary><div className="catalog-filter-fields">{children}</div></details>;
}
