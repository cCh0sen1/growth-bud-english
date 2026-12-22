(() => {
  const $ = id => document.getElementById(id);
  const topics = {
    动物朋友: '🐱cat猫 🐶dog狗 🐰rabbit兔子 🐦bird鸟 🐟fish鱼 🐘elephant大象 🐼panda熊猫 🦁lion狮子 🐵monkey猴子 🐯tiger老虎',
    水果篮子: '🍎apple苹果 🍌banana香蕉 🍐pear梨 🍊orange橙子 🍓strawberry草莓 🍉watermelon西瓜 🍇grapes葡萄 🍑peach桃子 🍒cherries樱桃 🍍pineapple菠萝',
    彩虹颜色: '🔴red红色 🟠orange橙色 🟡yellow黄色 🟢green绿色 🔵blue蓝色 🟣purple紫色 🟤brown棕色 ⚫black黑色 ⚪white白色 🩷pink粉色',
    美味食物: '🥛milk牛奶 🍞bread面包 🥚egg鸡蛋 🧀cheese奶酪 🍚rice米饭 🍰cake蛋糕 🍕pizza披萨 🥕carrot胡萝卜 🍪cookie饼干 🍅tomato西红柿',
    出发旅行: '🚗car汽车 🚌bus公交车 🚂train火车 🚲bike自行车 ✈️plane飞机 🚢ship轮船 🚀rocket火箭 🚕taxi出租车 🚁helicopter直升机 🚚truck卡车',
    大自然: '☀️sun太阳 🌙moon月亮 ⭐star星星 ☁️cloud云 🌈rainbow彩虹 🌳tree树 🌸flower花 🍃leaf叶子 🌧️rain雨 ❄️snow雪',
    我的身体: '👁️eye眼睛 👂ear耳朵 👃nose鼻子 👄mouth嘴 ✋hand手 🦶foot脚 🦷tooth牙齿 👅tongue舌头 🦵leg腿 💪arm手臂',
    日常用品: '📘book书 ✏️pencil铅笔 🎒backpack书包 🔑key钥匙 🪑chair椅子 🛏️bed床 🕒clock时钟 ☂️umbrella雨伞 🧢cap帽子 👟shoe鞋子'
  };
  const groups = Object.values(topics).map(line => line.split(' ').map(id => {
    const [,icon,word,meaning] = id.match(/^([^a-z]+)([a-z]+)(.+)$/);
    return {id, icon, word, meaning};
  }));
  const all = groups.flat(), names = [...Object.keys(topics),'我的收藏','再练一次'];
  const key = 'garden-en-' + $('studio').dataset.learner;
  let saved = {stars:[], misses:[], seen:[], positions:{}};
  try { Object.assign(saved, JSON.parse(localStorage.getItem(key))); } catch {}
  let group = 0, mode = 0, pos = 0, round = [], score = 0, locked = false;
  const pool = () => groups[group] || all.filter(c => (group === groups.length ? saved.stars : saved.misses).includes(c.id));
  function save() {
    try { localStorage.setItem(key, JSON.stringify(saved)); }
    catch { $('count').textContent = '仅本次有效'; }
  }
  function shuffle(items) {
    const copy = [...items];
    for (let i=copy.length-1; i>0; i--) {
      const j = Math.floor(Math.random()*(i+1));
      [copy[i],copy[j]] = [copy[j],copy[i]];
    }
    return copy;
  }
  function menu() {
    $('count').textContent = '已听 ' + saved.seen.length + ' / ' + all.length;
    $('themes').innerHTML = names.map((name,i) => {
      const list = groups[i];
      const count = list ? list.filter(c=>saved.seen.includes(c.id)).length + '/10' :
        (i===groups.length ? saved.stars : saved.misses).length;
      return `<button aria-pressed="${i===group}"><span>${list ? list[0].icon : i===groups.length?'☆':'↻'}　${name}</span><small>${count}</small></button>`;
    }).join('');
    [...$('themes').children].forEach((button,i)=>button.onclick=()=>{group=i;start(0)});
    [...$('modes').children].forEach((button,i)=>{
      button.setAttribute('aria-pressed',i===mode);
      button.onclick=()=>start(i);
    });
  }
  const area = $('exercise');
  function start(next) {
    mode=next; score=0;
    round = mode ? shuffle(pool()).slice(0,5) : pool();
    pos = mode ? 0 : Math.min(saved.positions[group] || 0, Math.max(0,round.length-1));
    render();
  }
  function render() {
    window.stopVoice();
    menu(); locked=false;
    if (!round.length) {
      area.innerHTML = '<img width="140" src="/static/buddy.svg" alt="小芽"><h2>' +
        (group===groups.length?'点词卡上的星星，就能收藏单词':'暂时没有需要重练的单词') +
        '</h2><button class="button primary" id="back">去学单词</button>';
      $('back').onclick=()=>{group=0;start(0)};
      return;
    }
    if(pos===round.length) {
      area.innerHTML = `<img width="135" src="/static/buddy.svg" alt="小芽"><h2>这一轮答对了 ${score} / ${round.length} 题</h2><p>还有 ${saved.misses.length} 个单词可以再练。</p><button id="again" class="button primary">再来一轮</button> <button id="cards" class="button ghost">回到词卡</button>`;
      $('again').onclick=()=>start(mode);
      $('cards').onclick=()=>start(0);
      return;
    }
    const card=round[pos], starred=saved.stars.includes(card.id);
    const audio = '<button class="say" id="say">▶　听发音</button><button class="slower" id="slow">慢速</button>';
    area.innerHTML = `<div class="counter">${names[group]}　${pos+1} / ${round.length}<progress value="${pos+1}" max="${round.length}"></progress></div>`;
    if (!mode) {
      area.innerHTML += `<div class="picture">${card.icon}</div><h2 lang="en">${card.word}</h2><div class="meaning">${card.meaning}</div><div>${audio}</div>
      <div class="turn"><button id="prev">← 上一张</button><button id="star" aria-pressed="${starred}">${starred?'★ 已收藏':'☆ 收藏'}</button><button id="next">下一张 →</button></div>`;
      $('star').onclick=()=>{
        saved.stars=starred?saved.stars.filter(id=>id!==card.id):[...saved.stars,card.id];
        save();start(0);
      };
      for(const [id,step] of [['prev',-1],['next',1]]) $(id).onclick=()=>{
        pos=(pos+step+round.length)%round.length;
        saved.positions[group]=pos;save();render();
      };
    } else {
      const groupCards=groups.find(list=>list.includes(card));
      const options=shuffle([card,...shuffle(groupCards.filter(c=>c!==card)).slice(0,2)]);
      area.innerHTML += (mode===1 ? '<h2>听一听，选出对应的图</h2>'+audio :
        `<div class="picture compact">${card.icon}</div><b>哪个单词和图片相配？</b>`) +
        '<div class="picks">'+options.map(c=>`<button aria-label="${mode===1?c.meaning:c.word}">${mode===1?c.icon:c.word}</button>`).join('')+'</div><div id="response" aria-live="polite"></div>';
      area.querySelectorAll('.picks button').forEach((btn,i)=>btn.onclick=()=>{
        if(locked)return;
        locked=true;
        const ok=options[i]===card;
        score+=Number(ok);
        saved.misses=saved.misses.filter(id=>id!==card.id);
        if(!ok) saved.misses.push(card.id);
        save();menu();
        btn.classList.add(ok?'right':'wrong');
        area.querySelectorAll('.picks button')[options.indexOf(card)].classList.add('right');
        $('response').innerHTML=`<b>${ok?'答对啦！':'一起记一记'} ${card.icon} ${card.word} · ${card.meaning}</b> <button id="listen">再听</button> <button class="button primary" id="next">${pos+1===round.length?'看结果':'下一题 →'}</button>`;
        $('listen').onclick=()=>speak(1);
        $('next').onclick=()=>{pos++;render()};
      });
    }
    function speak(rate) {
      window.playVoice(card.word,rate,()=>{
        if(!saved.seen.includes(card.id))saved.seen.push(card.id);
        save();menu();
      });
    }
    if($('say')) {
      $('say').onclick=()=>speak(.9);
      $('slow').onclick=()=>speak(.6);
    }
  }
  start(0);
})();
