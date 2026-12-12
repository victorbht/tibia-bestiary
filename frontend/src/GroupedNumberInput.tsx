import {useRef,type InputHTMLAttributes} from 'react';
import {groupNumber,ungroupNumber,groupedCaret} from './groupedNumber.mjs';
type Props=Omit<InputHTMLAttributes<HTMLInputElement>,'value'|'onChange'|'type'> & {value:string;onChange:(value:string)=>void};
export default function GroupedNumberInput({value,onChange,...props}:Props){
 const ref=useRef<HTMLInputElement>(null);
 return <input {...props} ref={ref} type="text" inputMode="numeric" autoComplete="off" spellCheck={false} value={groupNumber(value)} onChange={event=>{
  const text=event.target.value,caret=event.target.selectionStart??text.length;
  let next=ungroupNumber(text);if(next===null)return;
  let before=text.slice(0,caret).replace(/\D/g,'').length;
  const inputType=(event.nativeEvent as InputEvent).inputType;
  // Backspace/Delete on a separator should remove the adjacent digit, not trap the caret.
  if(next===value&&text.length<groupNumber(value).length){
   const index=inputType==='deleteContentBackward'?before-1:before;
   if(index>=0&&index<next.length){next=next.slice(0,index)+next.slice(index+1);if(inputType==='deleteContentBackward')before--}
  }
  next=ungroupNumber(next)!;onChange(next);
  const position=groupedCaret(groupNumber(next),Math.max(0,before));
  requestAnimationFrame(()=>{if(ref.current===document.activeElement)ref.current?.setSelectionRange(position,position)});
 }}/>
}
