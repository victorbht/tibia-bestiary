import{Package}from'lucide-react';
import{imbuementItemSprites}from'./imbuementItemSprites';
export default function ImbuementItemSprite({name,quantity}:{name:string;quantity?:number}){
 const sprite=imbuementItemSprites[name.toLowerCase().replace(/\s+/g,' ').trim()];
 const label=quantity===undefined?name:`${quantity.toLocaleString('pt-BR')}× ${name}`;
 return <span className="imbue-item-sprite" title={label} role={quantity===undefined?undefined:'img'} aria-label={quantity===undefined?undefined:label} aria-hidden={quantity===undefined?true:undefined}>{sprite?<img src={sprite.src} alt="" draggable={false}/>:<Package size={24}/>} {quantity!==undefined&&<span className="imbue-sprite-quantity">{quantity.toLocaleString('pt-BR')}</span>}</span>;
}
