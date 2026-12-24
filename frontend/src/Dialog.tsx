import {useEffect,useId,useRef,type ReactNode} from 'react';
import {createPortal} from 'react-dom';
import {X} from 'lucide-react';
import './dialog.css';
let locks=0,previousOverflow='';
/** Native modal stack keeps focus and Escape in the topmost dialog. */
export default function Dialog({title,children,onClose,className='',footer,busy=false,initialFocus}:{title:string;children:ReactNode;onClose:()=>void;className?:string;footer?:ReactNode;busy?:boolean;initialFocus?:string}){
 const ref=useRef<HTMLDialogElement>(null),heading=useId();
 useEffect(()=>{
  const dialog=ref.current;if(!dialog)return;
  const origin=document.activeElement instanceof HTMLElement?document.activeElement:null;
  if(locks++===0){previousOverflow=document.body.style.overflow;document.body.style.overflow='hidden'}
  dialog.showModal();
  if(initialFocus)dialog.querySelector<HTMLElement>(initialFocus)?.focus({preventScroll:true});
  return()=>{dialog.close();if(--locks===0)document.body.style.overflow=previousOverflow;if(origin?.isConnected&&!origin.closest('[inert]'))origin.focus({preventScroll:true})};
 },[]);
 return createPortal(<dialog ref={ref} role="dialog" aria-modal="true" aria-labelledby={heading} className={`dialog tracker-dialog ${className}`} onCancel={event=>{event.preventDefault();event.stopPropagation();if(!busy)onClose()}}><header className="dialog-header"><h3 id={heading}>{title}</h3><button type="button" className="icon-button" disabled={busy} title="Fechar" aria-label={`Fechar ${title}`} onClick={onClose}><X size={20}/></button></header><div className="dialog-content">{children}</div>{footer&&<footer className="dialog-footer">{footer}</footer>}</dialog>,document.body);
}
