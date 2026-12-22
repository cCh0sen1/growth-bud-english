(() => {
  const canvas = document.getElementById("trend-chart");
  if (!canvas) return;
  const data = window.trendData || [];
  const ctx = canvas.getContext("2d");
  const ratio = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  canvas.width = rect.width * ratio;
  canvas.height = 280 * ratio;
  ctx.scale(ratio, ratio);
  const width = rect.width, height = 280, pad = 38;
  ctx.font = "12px Microsoft YaHei";
  ctx.strokeStyle = "#e3e9e6"; ctx.fillStyle = "#71827e"; ctx.lineWidth = 1;
  [1,2,3].forEach(level => {
    const y = height - pad - (level - 1) * ((height - pad * 2) / 2);
    ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(width - 16, y); ctx.stroke();
    ctx.fillText(`${level}级`, 5, y + 4);
  });
  if (!data.length) { ctx.fillText("完成练习后显示真实难度变化", pad + 20, height / 2); return; }
  const step = (width - pad - 26) / Math.max(1, data.length - 1);
  const point = (d, i) => ({x: pad + i * step, y: height - pad - (d.difficulty - 1) * ((height - pad * 2) / 2)});
  ctx.strokeStyle = "#247b68"; ctx.lineWidth = 3; ctx.lineJoin = "round";
  ctx.beginPath(); data.forEach((d,i) => { const p=point(d,i); i ? ctx.lineTo(p.x,p.y) : ctx.moveTo(p.x,p.y); }); ctx.stroke();
  data.forEach((d,i) => { const p=point(d,i); ctx.beginPath(); ctx.arc(p.x,p.y,5,0,Math.PI*2); ctx.fillStyle=d.is_correct ? "#247b68" : "#fff"; ctx.fill(); ctx.strokeStyle="#247b68"; ctx.lineWidth=2; ctx.stroke(); });
})();
