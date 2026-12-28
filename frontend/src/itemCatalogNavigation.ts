export function openItemCatalog(name?:string){window.dispatchEvent(new CustomEvent('tracker:open-item-catalog',{detail:{name}}))}
