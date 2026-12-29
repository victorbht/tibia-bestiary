export default function BestiaryPager({page,pages,size,onPage,onSize,bottom=false}:{page:number;pages:number;size:number;onPage:(page:number)=>void;onSize:(size:number)=>void;bottom?:boolean}) {
 return <nav className={`pager-controls bestiary-pager ${bottom?'bottom':'top'}`} aria-label={`Paginação ${bottom?'inferior':'superior'} do Bestiary`}>
  <label>Exibir<select aria-label={bottom?'Criaturas por página no fim da lista':'Criaturas por página'} value={size} onChange={e=>onSize(Number(e.target.value))}>{[10,25,50,100].map(n=><option key={n} value={n}>{n}</option>)}</select></label>
  <button type="button" className="small-button" disabled={page<=1} onClick={()=>onPage(page-1)}>Anterior</button>
  <span aria-live="polite">{page} / {pages}</span>
  <button type="button" className="small-button" disabled={page>=pages} onClick={()=>onPage(page+1)}>Próxima</button>
 </nav>;
}
