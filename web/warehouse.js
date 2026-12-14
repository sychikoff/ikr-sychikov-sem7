// Аксонометрия склада. Состав техники меняется вместе с числом водителей.
function warehouse(drivers) {
  const navy='#15418c', blue='#195ddc', edge='#5e94e7', steel='#9ebfee';
  const white=['#fff','#edf5ff','#d6e6fe'], pale=['#f7fbff','#dbecff','#bbd7ff'];
  const cobalt=['#629dff',blue,'#0e43ad'], dark=['#5b85c7','#285495',navy];
  const point=(x,y,z=0)=>[170+x-y,116+(x+y)*.45-z];
  const coord=p=>point(...p).map(t=>+t.toFixed(2)).join(',');
  let art='<svg viewBox="0 -12 344 222" stroke-linejoin="round" stroke-linecap="round">';
  function face(c,arr,outline=steel,width=.75){
    art+='<polygon points="'+arr.map(coord).join(' ')+'" fill="'+c+'" stroke="'+outline+'" stroke-width="'+width+'"/>';
  }
  function line(points,color,width=1,dash='none'){
    art+='<polyline points="'+points.map(coord).join(' ')+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" stroke-dasharray="'+dash+'"/>';
  }
  function block(x,y,z,w,d,h,c=white,stroke=steel,lw=.75) {
    let r=x+w,b=y+d,t=z+h;
    face(c[1],[[x,b,t],[r,b,t],[r,b,z],[x,b,z]],stroke,lw);
    face(c[2],[[r,b,t],[r,y,t],[r,y,z],[r,b,z]],stroke,lw);
    face(c[0],[[x,y,t],[r,y,t],[r,b,t],[x,b,t]],stroke,lw);
  }
  function cargo(x,y,z,w,d,h,shade=white){
    block(x,y,z,w,d,h,shade);
    const a=x+w*.48,b=y+d*.5;
    line([[a,y,z+h],[a,y+d,z+h],[a,y+d,z]],steel,1.5);
    line([[x,b,z+h],[x+w,b,z+h],[x+w,b,z]],steel,1.5);
    line([[x+w,y+d*.64,z+h*.7],[x+w,y+d*.87,z+h*.7]],edge,1.8);
  }
  function rack(x,y,count,levels) {
    const w=26,step=32,H=levels*23+2;
    block(x,y,0,w,count*step,1,pale,steel);
    for(let j=0;j<=count;j++)block(x,y+j*step,0,1.6,1.5,H,pale,edge);
    for(let i=0;i<levels;i++){
      let z=i*23;
      block(x,y,z+1,w,step*count,2,[(i===levels-1?'#f5faff':'#d8eaff'),edge,edge],edge);
      for(let j=0;j<count;j++){
        let Y=y+j*step;
        if((j*3+i*2+count)%7===1)continue;
        if((i+j)%3===0){
          cargo(x+3,Y+3,z+3,21,12,15,white);
          cargo(x+3,Y+16,z+3,21,12,15,pale);
        }else cargo(x+3,Y+3,z+3,20,26,16,(j+i)%2?white:pale);
      }
      line([[x+w,y,z+3],[x+w,y+step*count,z+3]],blue,1.4);
      line([[x,y+step*count,z+3],[x+w,y+step*count,z+3]],edge,1.2);
    }
    for(let j=0;j<=count;j++)block(x+w-1,y+j*step,0,1.7,1.5,H,cobalt,blue,.5);
    const end=y+step*count;
    line([[x,end,1],[x+w,end,H],[x,end,H],[x+w,end,1]],edge,1.2);
  }
  function truck(x,y){
    const wheel=(X,Y,R)=>{
      const [u,v]=point(X,Y,R);
      art+='<g transform="translate('+u+' '+v+') skewY(23)"><ellipse rx="'+R*.84+'" ry="'+R+'" fill="#113679"/><ellipse rx="'+R*.42+'" ry="'+R*.52+'" fill="#d4e9ff"/></g>';
    };
    block(x-24,y-14,0,55,32,.2,pale,'none');
    for(let off of [-7,5])block(x-37,y+off,2,21,2,1,dark,navy);
    block(x-17,y-10,5,41,21,10,cobalt,navy);
    block(x+9,y-10,13,16,21,7,cobalt,navy);
    block(x+7,y-8,15,3,14,10,dark,navy);
    block(x-5,y-7,15,12,13,2,dark,navy);
    for(const off of [-9,9]){
      line([[x-12,y+off,14],[x-8,y+off,36],[x+9,y+off,36],[x+11,y+off,18]],navy,2);
      block(x-20,y+off,3,2,2,38,dark,navy);
    }
    block(x-10,y-11,35,22,22,2,cobalt,navy);
    line([[x-19,y-9,41],[x-19,y+10,41]],navy,2);
    line([[x-19,y-9,22],[x-19,y+10,22]],navy,2);
    wheel(x-9,y+11,6.5);wheel(x+16,y+11,5);
    line([[x+6,y+11,12],[x+16,y+11,12]],'#f7fbff',1.5);
  }
  for(let i=-80;i<=100;i+=20){
    line([[i,-76],[i,94]],'#e3efff',.8);
    line([[-86,i],[92,i]],'#e3efff',.8);
  }
  line([[-31,94],[-31,-42],[82,-42]],'#94baff',1.4,'5 4');
  line([[45,88],[45,30],[95,30]],'#94baff',1.4,'5 4');
  rack(-78,-38,4,3);
  rack(8,-73,3,3);
  if(drivers===2)truck(71,-7);
  else {
    block(56,-26,1,28,31,2,pale,edge);
    cargo(58,-24,3,24,27,15);
    cargo(58,-24,18,24,27,15,pale);
  }
  truck(13,57);
  return art+'</svg>';
}
