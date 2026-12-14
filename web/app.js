'use strict';
const $=id=>document.getElementById(id);
const fmt=(x,n=1)=>x.toFixed(n).replace('.',',');
const net=DATA.networks[DATA.selected];
function predict(x){
  let v=x.map((a,i)=>(a-DATA.mean[i])/DATA.scale[i]);
  net.weights.forEach((matrix,j)=>{
    v=net.bias[j].map((bias,k)=>{
      let s=bias;
      for(let i=0;i<v.length;i++)s+=v[i]*matrix[i][k];
      return j===net.weights.length-1?s:Math.max(0,s);
    });
  });
  return v[0]*DATA.y_scale+DATA.y_mean;
}
const crew=[1,1,1];
const clock=(h,rich=false)=>{
  const m=Math.round(h*60),a=Math.floor(m/60),b=String(m%60).padStart(2,'0');
  return rich?a+' <small>ч</small> '+b+' <small>мин</small>':a+' ч '+b+' мин';
};
const labels=['Диспетчеры','Кладовщики','Водители погрузчика'];
labels.forEach((label,i)=>{
  const row=document.createElement('div');
  row.className='row';
  row.innerHTML='<span>'+label+'</span><div class="pair" role="group" aria-label="'+label+'"></div>';
  for(const n of [1,2]){
    const b=document.createElement('button');
    b.textContent=n;
    b.onclick=()=>{crew[i]=n;render()};
    row.lastChild.append(b);
  }
  $('staff').append(row);
});
const plotArea=$('plot');
let seriesKey='',series=[],activeTruck=0;
const limit=n=>Math.min(160,Math.max(40,n));
const numberWords=(n,words)=>words[n%100>=11&&n%100<=14?2:n%10===1?0:n%10>=2&&n%10<=4?1:2];
function select(n){
  $('jobs').value=limit(n);
  render();
}
function plot(x){
  const key=[x[1],x[2],x[4]].join('/');
  if(key!==seriesKey){
    seriesKey=key;
    series=[1,2].map(n=>Array.from({length:121},(_,i)=>predict([40+i,x[1],x[2],n,x[4]])));
  }
  const n=x[0],w=$('curve').clientWidth,h=$('curve').clientHeight;
  if(!w||!h)return;
  const low=Math.floor(Math.min(...series.flat())/2)*2;
  const step=Math.max(1,Math.ceil((Math.max(...series.flat())-low)/4));
  const left=40,right=w-20,bottom=h-36,top=28;
  const X=v=>left+(v-40)*(right-left)/120,Y=v=>bottom-(v-low)*(bottom-top)/(4*step);
  const text=(x,y,t,anchor='middle',color='#536989')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" fill="'+color+'" font-size="13">'+t+'</text>';
  let s='<svg viewBox="0 0 '+w+' '+h+'" aria-hidden="true">';
  for(let j=0;j<=4;j++){
    let v=low+j*step,y=Y(v);
    s+='<path d="M'+left+' '+y+'H'+right+'" stroke="#e2eaf7"/>'+text(left-8,y+4,v+' ч','end');
  }
  const lines=series.map(arr=>arr.map((v,i)=>X(i+40).toFixed(2)+','+Y(v).toFixed(2)));
  s+='<path fill="#e5efff" fill-opacity=".8" d="M'+lines[0].join('L')+'L'+lines[1].slice().reverse().join('L')+'Z"/>';
  s+='<path d="M'+X(n)+' '+top+'V'+bottom+'" stroke="#1255db" stroke-dasharray="3 3" stroke-opacity=".65"/>';
  for(let v=40;v<=160;v+=w<450?40:20){
    if(Math.abs(X(v)-X(n))>38)s+=text(X(v),bottom+24,v);
  }
  s+='<rect x="'+(X(n)-19)+'" y="'+(bottom+7)+'" width="38" height="24" rx="6" fill="#1255db"/>'+text(X(n),bottom+24,n,'middle','white');
  const colors=x[3]===1?['#1255db','#527596']:['#527596','#1255db'];
  document.querySelector('.legend').classList.toggle('two',x[3]===2);
  for(const j of [2-x[3],x[3]-1]){
    s+='<path d="M'+lines[j].join('L')+'" fill="none" stroke="'+colors[j]+'" stroke-width="'+(j===x[3]-1?3:2.5)+'" stroke-linejoin="round" '+(j?'stroke-dasharray="7 5"':'')+'/>';
  }
  for(const j of [2-x[3],x[3]-1]){
    const chosen=x[3]===j+1;
    s+='<circle cx="'+X(n)+'" cy="'+Y(series[j][n-40])+'" r="'+(chosen?6:4)+'" stroke="'+(chosen?'white':colors[j])+'" fill="'+(chosen?colors[j]:'white')+'" stroke-width="2"/>';
  }
  $('curve').innerHTML=s+'<g id="hoverline" visibility="hidden"><path d="M0 '+top+'V'+bottom+'" stroke="#7295c8"/></g></svg>';
  plotArea.setAttribute('aria-valuenow',n);
  plotArea.setAttribute('aria-valuetext',n+' '+numberWords(n,['заявка','заявки','заявок'])+', '+clock(series[x[3]-1][n-40]));
  const pos=e=>limit(Math.round(40+(e.clientX-plotArea.getBoundingClientRect().left-left)*120/(right-left)));
  const tip=$('tip');
  tip.hidden=true;
  plotArea.onclick=e=>select(pos(e));
  plotArea.onpointermove=e=>{
    if(e.pointerType==='touch')return;
    const v=pos(e);
    $('hoverline').setAttribute('transform','translate('+X(v)+' 0)');
    $('hoverline').setAttribute('visibility','visible');
    tip.innerHTML='<b>'+v+' '+numberWords(v,['заявка','заявки','заявок'])+'</b>'+
      series.map((a,i)=>'<div>'+(i?'2 водителя':'1 водитель')+'<b>'+clock(a[v-40])+'</b></div>').join('');
    tip.hidden=false;
    tip.style.left=Math.max(0,Math.min(w-tip.offsetWidth,X(v)>w/2?X(v)-tip.offsetWidth-12:X(v)+12))+'px';
  };
  plotArea.onpointerleave=()=>{tip.hidden=true;$('hoverline').setAttribute('visibility','hidden')};
}
plotArea.onkeydown=e=>{
  const v=+$('jobs').value;
  const actions={Home:40,End:160,ArrowLeft:v-1,ArrowRight:v+1,ArrowUp:v+1,ArrowDown:v-1,PageUp:v+10,PageDown:v-10};
  if(Object.hasOwn(actions,e.key)){e.preventDefault();select(actions[e.key])}
};
function render(){
  document.querySelectorAll('.pair').forEach((p,i)=>Array.from(p.children).forEach((b,j)=>b.setAttribute('aria-pressed',crew[i]===j+1)));
  let ok=true;
  for(const id of ['jobs','pct']){
    const field=$(id),slider=$(id+'Slider'),valid=field.validity.valid;
    field.setAttribute('aria-invalid',!valid);
    $(id+'Error').hidden=valid;
    if(valid)slider.value=field.value;
    slider.style.setProperty('--fill',(100*(slider.value-slider.min)/(slider.max-slider.min))+'%');
    ok=ok&&valid;
  }
  $('invalid').hidden=ok;
  $('valid').hidden=!ok;
  $('day').textContent=$('jobs').validity.valid?fmt(+$('jobs').value*24/225,2)+' в сутки':'';
  if(!ok)return;
  const n=+$('jobs').value,p=+$('pct').value,x=[n,...crew,p];
  const other=predict([n,crew[0],crew[1],3-crew[2],p]);
  $('time').innerHTML=clock(predict(x),true);
  $('difference').innerHTML=(crew[2]===1?'С двумя водителями':'С одним водителем')+' - <b>'+clock(other)+'</b>';
  if(crew[2]!==activeTruck){
    $('warehouse').innerHTML=warehouse(crew[2]);
    activeTruck=crew[2];
  }
  plot(x);
  const band=DATA.groups[(crew[2]-1)*3+(n<=80?0:n<=120?1:2)];
  const load=n<=80?'до 80':n<=120?'от 81 до 120':'свыше 120';
  $('risk').innerHTML='<b>Средняя ошибка - '+Math.round(band.MAE_h*60)+' мин.</b> Для оценки использовали '+band.n+' '+numberWords(+band.n,['тестовый прогон','тестовых прогона','тестовых прогонов'])+' '+(crew[2]===1?'с одним водителем':'с двумя водителями')+' при нагрузке '+load+' заявок.'+(n>120&&crew[2]===1?' Очередь к водителю быстро растёт.':'');
}

for(const id of ['jobs','pct']){
  $(id).oninput=render;
  $(id+'Slider').oninput=()=>{$(id).value=$(id+'Slider').value;render()};
}
$('reset').onclick=()=>{$('jobs').value=63;$('pct').value=25.4;crew.fill(1);render()};
function tab(main){
  $('mainTab').setAttribute('aria-pressed',main);
  $('testTab').setAttribute('aria-pressed',!main);
  $('forecast').hidden=!main;$('testing').hidden=main;
  if(main)render();
}
$('mainTab').onclick=()=>tab(true);
$('testTab').onclick=()=>tab(false);
const names={MLP_32:'Нейросеть 32',MLP_64_32:'Нейросеть 64 → 32',median:'Медиана',linear:'Линейная регрессия',tree:'Дерево решений',boosting:'Градиентный бустинг'};
$('scores').innerHTML=DATA.scores.sort((a,b)=>a.MAE_h-b.MAE_h).map(a=>'<tr class="'+(a.model===DATA.selected?'winner':'')+'"><td>'+names[a.model]+'</td><td>'+fmt(a.MAE_h,3)+'</td><td>'+fmt(a.RMSE_h,3)+'</td><td>'+fmt(a.R2,3)+'</td></tr>').join('');
const diff=Math.round(Math.abs(DATA.scores.find(a=>a.model===DATA.selected).MAE_h-DATA.scores.find(a=>a.model==='boosting').MAE_h)*3600);
const layers=DATA.selected.slice(4).split('_');
$('explanation').textContent='Для приложения выбрали сеть '+(layers.length===2?'с двумя скрытыми слоями ('+layers.join(' и ')+' нейрона)':'с одним скрытым слоем ('+layers[0]+' нейрона)')+'. Она показала меньшую MAE на валидации. На тесте её MAE отличается от результата бустинга на '+diff+' с.';
window.addEventListener('resize',()=>{if(!$('forecast').hidden)render()});
render();
