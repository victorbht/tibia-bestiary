// Keep values ungrouped for validation/API requests; group only their presentation.
export function ungroupNumber(text){
 const digits=text.replace(/[.\s\u00a0\u202f]/g,'');
 return /^\d*$/.test(digits)?digits.replace(/^0+(?=\d)/,''):null;
}
export function groupNumber(digits){return /^\d+$/.test(digits)?digits.replace(/\B(?=(\d{3})+(?!\d))/g,'.'):digits;}
export function groupedCaret(text,digitCount){
 if(digitCount<=0)return 0;
 let count=0;for(let i=0;i<text.length;i++)if(/\d/.test(text[i])&&++count===digitCount)return i+1;
 return text.length;
}
