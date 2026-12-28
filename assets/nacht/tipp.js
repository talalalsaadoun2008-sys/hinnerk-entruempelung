/* Hinnerk: Tipp am Haus. Gelbe Punkte auf den Stockwerken (B) und gelbe Zeile über den Knöpfen (C).
   Die Punkte sind immer da, wenn das Haus zu sehen ist. Die Zeile verschwindet, sobald der Kunde einmal aufs Haus oder einen Knopf drückt.
   e1.js und haus/ bleiben unverändert. */
(function(){
  var b=document.querySelector('.e1 .buehne');if(!b)return;
  var pk=b.querySelector('.tipp-punkte'),ls=b.querySelector('.tipp-leiste'),cv=b.querySelector('canvas'),held=b.querySelector('.held');
  // Punkte am Haus in Metern (wie die Trefferflächen des 3D-Hauses: x entlang der Front, y Tiefe, z Höhe)
  var P={dach:[7.5,-.3,11.7],og2:[4.2,-1.5,8.1],og1:[4.2,-1.5,5.2],laden:[3.6,-.2,2.4],keller:[7.2,-.2,.5],garage:[18.7,-1.25,1.5]};
  var weg=false,els={};
  if(pk)[].forEach.call(pk.querySelectorAll('[data-k]'),function(e){els[e.dataset.k]=e});
  function aus(){if(!weg){weg=true;b.classList.add('getippt')}}
  b.addEventListener('pointerdown',function(e){if(e.target===cv||(e.target.closest&&e.target.closest('.wahl')))aus()},true);
  b.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('.wahl,[data-oeffne]'))aus()},true);
  function leiste(){var a=b.querySelector('.auswahl');if(!a||!ls)return;var rb=b.getBoundingClientRect(),ra=a.getBoundingClientRect();ls.style.bottom=Math.round(rb.bottom-ra.top+12)+'px'}
  addEventListener('resize',leiste);leiste();setTimeout(leiste,600);
  function proj(C,p){var m=C.matrixWorldInverse.elements,q=C.projectionMatrix.elements,x=p[0],y=p[1],z=p[2],
    vx=m[0]*x+m[4]*y+m[8]*z+m[12],vy=m[1]*x+m[5]*y+m[9]*z+m[13],vz=m[2]*x+m[6]*y+m[10]*z+m[14],vw=m[3]*x+m[7]*y+m[11]*z+m[15],
    cx=q[0]*vx+q[4]*vy+q[8]*vz+q[12]*vw,cy=q[1]*vx+q[5]*vy+q[9]*vz+q[13]*vw,cw=q[3]*vx+q[7]*vy+q[11]*vz+q[15]*vw;
    return [cx/cw,cy/cw,cw]}
  function drin(x,y,r){return r&&x>r.left-14&&x<r.right+14&&y>r.top-14&&y<r.bottom+14}
  var mal=0;
  function los(){
    if(b.classList.contains('ohne3d')||!pk)return;
    if(!window.T||!T.C){if(++mal<200)setTimeout(los,300);return}
    (function bild(){
      if(b.dataset.status==='haus'){
        var rb=b.getBoundingClientRect();
        if(rb.bottom>0){
          var rc=cv.getBoundingClientRect(),rh=held?held.getBoundingClientRect():null,rl=ls?ls.getBoundingClientRect():null,rk=b.querySelector('.kopf').getBoundingClientRect();
          for(var k in els){
            var p=proj(T.C,P[k]),x=rc.left+(p[0]*.5+.5)*rc.width,y=rc.top+(-p[1]*.5+.5)*rc.height,
                ok=p[2]>0&&x>rb.left+16&&x<rb.right-16&&y>rk.bottom+8&&(!rl||y<rl.top-8)&&!drin(x,y,rh),e=els[k];
            e.style.transform='translate('+(x-rb.left).toFixed(1)+'px,'+(y-rb.top).toFixed(1)+'px)';
            e.classList.toggle('zu',!ok);e.classList.toggle('links',x>rb.right-210);
          }
          pk.classList.add('da');
        }
      }
      requestAnimationFrame(bild);
    })();
  }
  los();
})();
