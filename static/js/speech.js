(() => {
  const status = document.querySelector('.speech-status');
  const synth = window.speechSynthesis;
  let player, epoch=0;
  window.stopVoice = () => {
    epoch++;
    player?.pause();
    synth?.cancel();
    status.textContent='';
  };
  window.playVoice = (word, rate, done) => {
    window.stopVoice();
    const id=epoch;
    const finish=()=>{
      if(id!==epoch)return;
      status.textContent='播放完成，可以再听一次。';
      done?.();
    };
    const fail=()=>{if(id===epoch) status.textContent='播放失败，请检查本机英文语音和音量。'};
    function fallback(){
      if(id!==epoch)return;
      const voice=synth?.getVoices().find(v=>v.localService && /^en[-_]/i.test(v.lang));
      if(!voice)return fail();
      const speech=new SpeechSynthesisUtterance(word);
      speech.voice=voice;
      speech.lang=voice.lang;
      speech.rate=rate;
      speech.onend=finish;
      speech.onerror=fail;
      synth.speak(speech);
    }
    status.textContent='正在播放……';
    if(!/^[a-z]+$/.test(word))return fallback();
    player=new Audio('/static/audio/'+word+'.wav');
    player.playbackRate=rate;
    player.onended=finish;
    player.play().catch(fallback);
  };
  window.addEventListener('pagehide', window.stopVoice);
  document.querySelectorAll('[data-speech]').forEach(button=>{
    button.onclick=()=>window.playVoice(button.dataset.speech,.85);
  });
})();
