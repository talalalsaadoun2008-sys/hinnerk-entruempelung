/* Unterseiten: gelber Punkt auf dem Stockwerk, um das es auf der Seite geht (Haus im Kopfbereich). */
(function(){
  var b=document.querySelector('.e1 .buehne.unter[data-etage]');if(!b)return;
  var e=b.querySelector('.tipp-punkte [data-k]'),h=b.querySelector('.held');if(!e)return;
  // Lage der Stockwerke im Bild (Anteil von Breite und Höhe), Bildgröße und Bildausschnitt wie in unter.css
  var R={breit:{iw:2576,ih:1153,px:1,py:.4,dach:[.616,.248],og2:[.71,.337],og1:[.71,.455],laden:[.72,.585],keller:[.726,.683],garage:[.935,.709]},
         hoch:{iw:1180,ih:2557,px:.5,py:.62,dach:[.098,.384],og2:[.34,.442],og1:[.501,.508],laden:[.259,.726],keller:[.372,.663],garage:[.966,.601]}};
  function setz(){
    var r=R[innerWidth<=760?'hoch':'breit'],p=r[e.dataset.k],W=b.clientWidth,H=b.clientHeight,k=Math.max(W/r.iw,H/r.ih),dw=r.iw*k,dh=r.ih*k,
        x=(W-dw)*r.px+p[0]*dw,y=(H-dh)*r.py+p[1]*dh,q=b.getBoundingClientRect(),t=h.getBoundingClientRect(),
        ueber=x+q.left>t.left-14&&x+q.left<t.right+14&&y+q.top>t.top-14&&y+q.top<t.bottom+14;
    e.style.transform='translate('+x.toFixed(1)+'px,'+y.toFixed(1)+'px)';
    e.classList.toggle('zu',x<16||x>W-16||y<80||y>H-12||ueber);e.classList.toggle('links',x>W-210);
  }
  addEventListener('resize',setz);setz();
})();
