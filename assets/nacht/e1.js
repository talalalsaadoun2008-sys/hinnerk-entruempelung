window.TA_START=function(zwang){
  var s=document.querySelector('.e1');if(!s||s.dataset.los)return;
  var tafel=!window.TA_FENSTER&&innerHeight>1700;s.classList.toggle('tafel',tafel);
  // Als Tafel neben den anderen: ruhiges, fertiges Bild. Im Fenster oder beim Anfassen: alles lebt
  if(tafel&&zwang!==1){if(s.dataset.still)return;s.dataset.still=1;s.querySelectorAll('.fensterreihe li').forEach(function(l){l.classList.add('an')});addEventListener('resize',window.TA_START);['pointermove','pointerdown'].forEach(function(e){s.addEventListener(e,function(){window.TA_START(1)},{once:true})});return}
  s.dataset.los=1;if(!tafel){s.querySelectorAll('.fensterreihe li').forEach(function(l){l.classList.remove('an')});s.classList.add('js')}
  addEventListener('resize',function(){s.classList.toggle('tafel',!window.TA_FENSTER&&innerHeight>1700)});
  // Vorher und nachher wischen
  s.querySelectorAll('.wisch input').forEach(function(i){var w=i.parentNode;i.addEventListener('input',function(){w.style.setProperty('--p',i.value+'%')})});
  var fk=s.querySelector('.abspielen');if(fk)fk.addEventListener('click',function(){var v=s.querySelector('.film video');v.controls=true;v.play();s.querySelector('.film').classList.add('spielt')});
  // Auftritt und Fenster, die angehen
  var auf=[];s.querySelectorAll('main h2,main .einl,.liste li,.paare figure,.zitate blockquote,.wege,.fuss').forEach(function(e){e.classList.add('auf');auf.push(e)});var fi=s.querySelector('.film');if(fi)auf.push(fi);
  s.querySelectorAll('.liste,.paare,.zitate').forEach(function(l){[].forEach.call(l.children,function(k,i){k.style.setProperty('--d',(i*.06)+'s')})});
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('an');io.unobserve(e.target)}})},{threshold:.12});auf.forEach(function(e){io.observe(e)});
  var f=[].slice.call(s.querySelectorAll('.fensterreihe li')),io2=new IntersectionObserver(function(es){es.forEach(function(e){if(!e.isIntersecting)return;io2.unobserve(e.target);var i=f.indexOf(e.target);setTimeout(function(){e.target.classList.add('an')},matchMedia('(max-width:760px)').matches?160:350+i*420)})},{threshold:.55});f.forEach(function(e){io2.observe(e)});
  // Nummer immer im Blick: am Handy unten, am Computer oben, sobald das Startbild weg ist
  (function(){var u=s.querySelector('.unten-leiste'),o=s.querySelector('.fest'),z={o:1,k:0},st=function(){if(u)u.classList.toggle('weg',!!z.k);if(o)o.classList.toggle('da',!z.o)},b=function(q,n,t){var e=s.querySelector(q);if(!e)return;new IntersectionObserver(function(x){z[n]=x[x.length-1].isIntersecting?1:0;st()},{threshold:t}).observe(e)};b('.buehne','o',.12);b('.kontakt','k',.12)})();
  // 3D startet, sobald die Seite im Fenster laeuft, sonst beim ersten Zeigen oder Tippen
  var b=s.querySelector('.buehne'),an=false,mal=0;
  function los3(){if(an)return;if(!window.TA_HAUS){if(++mal<150)setTimeout(los3,100);return}an=true;TA_HAUS(b,window.TA_HAUS_OPT||{}).then(function(x){window.T=x}).catch(function(e){console.error(e);b.dataset.status='haus'})}
  los3();
};
if(document.querySelector('.e1'))TA_START();
