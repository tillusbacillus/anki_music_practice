const vm=require('vm'),assert=require('assert'),fs=require('fs');
const code=fs.readFileSync('src/controls.html','utf8').split('<script>')[1].split('</script>')[0];
async function test(speed,cancel){
 let now=0,tasks=[],sent=[],clicks=[],interval;
 const bpm={value:speed,validity:{valid:true}},panel={querySelector:s=>s==='strong'?{}:null},host={isConnected:true,querySelector:s=>s.includes('number')?bpm:s.startsWith('#')?panel:{}};
 class AudioContext{
 get currentTime(){return now/1000}
 resume(){} close(){}
 createOscillator(){return {frequency:{},connect(){},start(t){clicks.push(t)},stop(){}}}
 createGain(){return {connect(){},gain:{setValueAtTime(){},linearRampToValueAtTime(){}}}}
 }
 vm.runInNewContext(code,{AudioContext,window:{},document:{querySelector:()=>host},localStorage:{},pycmd:c=>sent.push([now,c]),setInterval:f=>interval=f,clearInterval:()=>interval=null,setTimeout:(f,t)=>tasks.push({f,t:now+t})});
 const action=a=>panel.onclick({target:{dataset:{action:a}}});
 action('record');await Promise.resolve();await Promise.resolve();
 for(now=0;now<25000;now++){
 if(cancel&&now===190)action('cancel');
 if(now%25===0)interval?.();
 tasks.filter(e=>e.t<=now).forEach(e=>e.f());tasks=tasks.filter(e=>e.t>now);
 }
 const rec=sent.filter(e=>e[1].includes('record-'));
 assert.equal(rec.length,cancel?0:1);
 if(!cancel){assert(Math.abs(rec[0][0]-60-480000/speed)<1.1);assert(Math.abs(clicks[8]*1000-rec[0][0])<1.1)}
}
(async()=>{for(const s of [20,60,117,300])await test(s,false);await test(300,true);console.log('Count-in and cancel passed')})();

