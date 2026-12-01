(() => {
  'use strict';
  const zh = document.documentElement.lang.toLowerCase().startsWith('zh');
  const say = (en, cn) => (zh ? cn : en);
  const $ = (s, p = document) => p.querySelector(s);
  const $$ = (s, p = document) => [...p.querySelectorAll(s)];
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const userPaused = new WeakSet();

  const ICON_PAUSE = '<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><rect x="3.5" y="2.5" width="3" height="11" rx="0.6"/><rect x="9.5" y="2.5" width="3" height="11" rx="0.6"/></svg>';
  const ICON_PLAY = '<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M4 2.5 13 8 4 13.5Z"/></svg>';

  const safePlay = (video) => {
    if (!video || reducedMotion || userPaused.has(video) || video.hidden) return;
    const rate = parseFloat(video.dataset.currentRate || video.dataset.defaultRate || '1');
    if (Number.isFinite(rate)) video.playbackRate = rate;
    const p = video.play();
    if (p && typeof p.catch === 'function') p.catch(() => {});
  };

  /* ---------------- 1. MOBILE MENU & STICKY TOC ---------------- */
  const menuBtn = $('.menu-button');
  const nav = $('.nav');
  if (menuBtn && nav) {
    menuBtn.addEventListener('click', () => {
      const open = menuBtn.getAttribute('aria-expanded') !== 'true';
      menuBtn.setAttribute('aria-expanded', String(open));
      nav.classList.toggle('open', open);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        menuBtn.setAttribute('aria-expanded', 'false');
        nav.classList.remove('open');
      }
    });
  }

  const tocLinks = $$('.toc a');
  if (tocLinks.length && 'IntersectionObserver' in window) {
    const obs = new IntersectionObserver(
      (entries) => {
        entries.filter((e) => e.isIntersecting).forEach((e) => {
          tocLinks.forEach((a) => a.classList.toggle('active', a.hash === '#' + e.target.id));
        });
      },
      { rootMargin: '-14% 0px -68% 0px' }
    );
    tocLinks.forEach((a) => {
      const target = document.getElementById(a.hash.slice(1));
      if (target) obs.observe(target);
    });
  }

  /* ---------------- 2. COPY BUTTONS ---------------- */
  $$('.copy-button').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const target = document.getElementById(btn.dataset.copy);
      if (!target) return;
      const orig = btn.textContent;
      try {
        await navigator.clipboard.writeText(target.textContent.trim());
        btn.textContent = say('Copied', '已复制');
        setTimeout(() => { btn.textContent = orig; }, 1600);
      } catch {
        btn.textContent = say('Select text', '请手动复制');
      }
    });
  });

  /* ---------------- 3. CHAPTERED PHYSICS FILM REEL ---------------- */
  const reel = $('#physics-reel');
  const REEL_CHAPTERS = [
    {
      id: 'city',
      src: 'media/city.mp4',
      poster: 'media/city.jpg',
      rate: 1,
      label: say('City fold', '折叠城市'),
      title: say('City Fold — Street-Level Real-Time Path Tracing', '折叠城市 — 街道实时路径追踪'),
      code: 'def step(w, dt): w.bend("ground", radius=29, beyond=-3.5, over=20)',
      caption: say(
        'Natural-language patch changes only rest curvature; a reduced-coordinate plate solver computes the 157.1° curl under 107 buildings.',
        '自然语言补丁仅修改地面自然曲率；约化坐标板求解器在 107 栋建筑自重下实时算出 157.1° 卷曲平衡。'
      ),
      metrics: [
        ['157.1°', say('Computed curl (rest 158.3°)', '实算卷曲角（静息 158.3°）')],
        ['0.01%', say('Hinge torque vs. weight moment', '铰链力矩静力学误差')],
        ['1.97 cm', say('Max drift across 182 bodies', '182 随动体最大偏移')],
        ['27.2 ms', say('Live 720p frame (3.73M tris)', '720p 实时帧（373 万面）')],
      ],
    },
    {
      id: 'side',
      src: 'media/city-side.mp4',
      poster: 'media/city-side.jpg',
      rate: 1,
      label: say('Plate side', '侧面弯板'),
      title: say('56-Strip Elastic City Plate Under Gravity (Side View)', '重力载荷下的 56 节弹性城市弯板（侧面）'),
      code: 'PlateSolver(strips=56, EI/L, implicit Lagrange + Rayleigh damping)',
      caption: say(
        'Side cross-section of two consecutive NL edits (lower tower, then fold street), revealing genuine cantilevered gravitational sag.',
        '连续两条指令（放下高塔与折叠街道）的侧面剖视，直观展示 56 节铰接板在建筑载荷下的弹性下垂。'
      ),
      metrics: [
        ['56 strips', say('Hinged reduced-coord chain', '约化坐标铰接板条')],
        ['1.2° sag', say('Deflection under building weight', '建筑自重引起弹性下垂')],
        ['0.01%', say('Moment balance across hinges', '各铰链力矩误差')],
        ['107 bldgs', say('Rigid loads riding the plate', '随板弯折的建筑载荷')],
      ],
    },
    {
      id: 'cube',
      src: 'media/cube.mp4',
      poster: 'media/cube.jpg',
      rate: 1,
      label: say('Cube friction', '双臂魔方'),
      title: say('Dual UR5e Solving a 27-Body Cube by Friction Alone', '双 UR5e 机械臂纯靠接触摩擦还原魔方'),
      code: 'CWS soft-step TGS · 3-DOF coplanar patch Coulomb friction',
      caption: say(
        'Controllers set joint motor targets only; finger-pad friction transfers all turning torque across 10 moves (54/54 stickers restored).',
        '控制器仅下发关节目标，扭矩完全由指垫库仑摩擦传递，10 步还原 54/54 色块，零脚本吸附。'
      ),
      metrics: [
        ['0.35°', say('Rotation slip across 10 turns', '10 步还原旋转滑移')],
        ['0.23 mm', say('Linear pad slip under grip', '夹持指垫线位移滑移')],
        ['54 / 54', say('Stickers solved on face', '色块全部精准归位')],
        ['+0.06%', say('5-slope Coulomb friction error', '五坡度库仑摩擦误差')],
      ],
    },
    {
      id: 'lab',
      src: 'media/lab.mp4',
      poster: 'media/lab.jpg',
      rate: 0.75,
      label: say('Multiphysics', '多物理场'),
      title: say('Coupled Rigid, Cloth, Soft-Body & Global-Pressure Liquid', '刚体、布料、软体与全局水压耦合实验场'),
      code: 'Multigrid global pressure + PBF · Newton VBD · Blender Cycles export',
      caption: say(
        'Glass tank buoyancy, cloth, soft body, rigid stack, and Unitree Go2 couple in one runtime and export via shared OpenPBR materials.',
        '玻璃水箱浮体、布料、软体、木箱堆与四足机器人在同一运行时双向耦合，并按统一 OpenPBR 导出至 Cycles。'
      ),
      metrics: [
        ['0.989', say('Cylinder buoyancy (ideal 1.0)', '水下浮力比（理想 1.0）')],
        ['+0.47%', say('1.6 m hydrostatic column contrast', '1.6 m 静水柱密度差')],
        ['128.80 N', say('Cloth–water load (exact 128.81)', '布兜承水拉力（理论 128.81）')],
        ['0.012', say('Indoor relMSE vs. Cycles', '室内材质对 Cycles 误差')],
      ],
    },
    {
      id: 'effects',
      src: 'media/effects.mp4',
      poster: 'media/effects.jpg',
      rate: 0.55,
      label: say('Gas & splash', '烟火飞溅'),
      title: say('Staggered-Grid Smoke, Fire & Rigid-Body Splash (0.55×)', '交错网格烟火与刚体入水飞溅（0.55× 慢放）'),
      code: 'Staggered MAC grid · 3 multigrid V-cycles · global-pressure fluid',
      caption: say(
        'Falling block impacts water, throwing droplets and rebounding buoyantly while 3 multigrid V-cycles project campfire and chimney plumes.',
        '落块砸入石池激起水花并受浮力弹起，同时 3 轮多重网格 V 循环推进篝火与烟囱体积羽流。'
      ),
      metrics: [
        ['6.51e-8', say('Gas relative face divergence', '烟气投影相对散度')],
        ['0.50 ms', say('Per step (210× vs. PhiFlow)', '单步耗时（210× PhiFlow）')],
        ['1.5%', say('Liquid sloshing period error', '液面晃荡周期误差')],
        ['0.032%', say('Thermal conduction constant error', '接触导热时间常数误差')],
      ],
    },
  ];

  let activeReelIdx = 0;
  let reelVideo = null;

  if (reel) {
    reelVideo = $('video', reel);
    const playBtn = $('[data-reel-play]', reel);
    const speedBtn = $('[data-reel-speed]', reel);
    const expandBtn = $('[data-reel-expand]', reel);
    const seekEl = $('[data-reel-seek]', reel);
    const chaptersWrap = $('[data-reel-chapters]', reel);
    const proofTitle = $('[data-proof-title]', reel);
    const proofCode = $('[data-proof-code]', reel);
    const proofMetrics = $('[data-proof-metrics]', reel);
    const proofCaption = $('[data-proof-caption]', reel);

    const speeds = [1, 0.5, 2];
    let speedMulIdx = 0;

    chaptersWrap.innerHTML = REEL_CHAPTERS.map(
      (c, i) => `<button class="film-chapter" type="button" data-ch="${i}" aria-current="${i === 0 ? 'true' : 'false'}"><i><span></span></i><em>${esc(c.label)}</em></button>`
    ).join('');
    const chButtons = $$('.film-chapter', chaptersWrap);

    const updateBars = () => {
      const prog = reelVideo.duration > 0 ? Math.min(1, reelVideo.currentTime / reelVideo.duration) : 0;
      chButtons.forEach((btn, i) => {
        const span = $('span', btn);
        span.style.width = i < activeReelIdx ? '100%' : i === activeReelIdx ? `${prog * 100}%` : '0%';
      });
      if (seekEl) seekEl.value = String(Math.round(prog * 1000));
    };

    const syncPlayIcon = () => {
      if (!playBtn) return;
      playBtn.innerHTML = reelVideo.paused ? ICON_PLAY : ICON_PAUSE;
      playBtn.setAttribute('aria-label', reelVideo.paused ? say('Play', '播放') : say('Pause', '暂停'));
    };

    const loadChapter = (idx, autoplay = true) => {
      activeReelIdx = (idx + REEL_CHAPTERS.length) % REEL_CHAPTERS.length;
      const ch = REEL_CHAPTERS[activeReelIdx];
      chButtons.forEach((b, i) => b.setAttribute('aria-current', String(i === activeReelIdx)));
      if (proofTitle) proofTitle.textContent = ch.title;
      if (proofCode) proofCode.textContent = ch.code;
      if (proofCaption) proofCaption.textContent = ch.caption;
      if (proofMetrics) {
        proofMetrics.innerHTML = ch.metrics
          .map(([v, l]) => `<div class="fpm-cell"><strong>${esc(v)}</strong><span>${esc(l)}</span></div>`)
          .join('');
      }
      const rate = ch.rate * speeds[speedMulIdx];
      reelVideo.dataset.defaultRate = String(ch.rate);
      reelVideo.dataset.currentRate = String(rate);
      reelVideo.poster = ch.poster;
      reelVideo.src = ch.src;
      reelVideo.load();
      reelVideo.playbackRate = rate;
      updateBars();
      if (autoplay) safePlay(reelVideo);
      syncPlayIcon();
    };

    chButtons.forEach((b, i) => {
      b.addEventListener('click', () => {
        userPaused.delete(reelVideo);
        loadChapter(i, true);
      });
    });

    reelVideo.addEventListener('timeupdate', updateBars);
    reelVideo.addEventListener('play', syncPlayIcon);
    reelVideo.addEventListener('pause', syncPlayIcon);
    reelVideo.addEventListener('ended', () => {
      loadChapter(activeReelIdx + 1, true);
    });
    reelVideo.addEventListener('click', () => {
      if (reelVideo.paused) {
        userPaused.delete(reelVideo);
        safePlay(reelVideo);
      } else {
        userPaused.add(reelVideo);
        reelVideo.pause();
      }
      syncPlayIcon();
    });

    if (playBtn) {
      playBtn.addEventListener('click', () => {
        if (reelVideo.paused) {
          userPaused.delete(reelVideo);
          safePlay(reelVideo);
        } else {
          userPaused.add(reelVideo);
          reelVideo.pause();
        }
        syncPlayIcon();
      });
    }

    if (speedBtn) {
      speedBtn.addEventListener('click', () => {
        speedMulIdx = (speedMulIdx + 1) % speeds.length;
        const mul = speeds[speedMulIdx];
        speedBtn.textContent = `${mul}×`;
        const base = REEL_CHAPTERS[activeReelIdx].rate;
        const rate = base * mul;
        reelVideo.dataset.currentRate = String(rate);
        reelVideo.playbackRate = rate;
      });
    }

    if (seekEl) {
      seekEl.addEventListener('input', () => {
        if (reelVideo.duration > 0) {
          reelVideo.currentTime = (Number(seekEl.value) / 1000) * reelVideo.duration;
          updateBars();
        }
      });
    }

    loadChapter(0, !reducedMotion);
    if (expandBtn) {
      expandBtn.addEventListener('click', () => {
        const ch = REEL_CHAPTERS[activeReelIdx];
        openLightbox(reelVideo, ch.title, ch.caption);
      });
    }
  }

  /* ---------------- 4. 2x2 LIVE DEMO TILES ---------------- */
  $$('.demo-tile').forEach((tile) => {
    const v = $('video', tile);
    const playBtn = $('[data-tile-play]', tile);
    const speedBtn = $('[data-tile-speed]', tile);
    const expandBtn = $('[data-tile-expand]', tile);
    if (!v) return;
    const baseRate = parseFloat(v.dataset.defaultRate || '1');
    v.dataset.currentRate = String(baseRate);
    v.playbackRate = baseRate;

    const sync = () => {
      if (!playBtn) return;
      playBtn.innerHTML = v.paused ? ICON_PLAY : ICON_PAUSE;
      playBtn.setAttribute('aria-label', v.paused ? say('Play', '播放') : say('Pause', '暂停'));
    };

    v.addEventListener('play', sync);
    v.addEventListener('pause', sync);
    v.addEventListener('click', () => {
      if (v.paused) { userPaused.delete(v); safePlay(v); }
      else { userPaused.add(v); v.pause(); }
      sync();
    });
    v.addEventListener('dblclick', () => expandBtn?.click());

    playBtn?.addEventListener('click', (e) => {
      e.stopPropagation();
      if (v.paused) { userPaused.delete(v); safePlay(v); }
      else { userPaused.add(v); v.pause(); }
      sync();
    });

    if (speedBtn) {
      const alt = baseRate < 0.8 ? 1 : 0.5;
      speedBtn.textContent = `${baseRate}×`;
      speedBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const cur = parseFloat(v.dataset.currentRate || String(baseRate));
        const next = Math.abs(cur - baseRate) < 0.05 ? alt : baseRate;
        v.dataset.currentRate = String(next);
        v.playbackRate = next;
        speedBtn.textContent = `${next}×`;
      });
    }

    expandBtn?.addEventListener('click', (e) => {
      e.stopPropagation();
      openLightbox(v, v.dataset.title, v.dataset.caption);
    });
    sync();
  });

  /* Viewport-aware autoplay for all videos */
  const allVideos = $$('.film-stage video, .demo-tile video');
  if (!reducedMotion && 'IntersectionObserver' in window) {
    const vio = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) safePlay(e.target);
          else e.target.pause();
        });
      },
      { threshold: 0.2 }
    );
    allVideos.forEach((v) => vio.observe(v));
  }

  /* ---------------- 5. VIDEO INSPECTION LIGHTBOX ---------------- */
  const lightbox = $('#cinema-lightbox');
  function openLightbox(sourceVideo, title, caption) {
    if (!lightbox || !sourceVideo) return;
    const lbVideo = $('video', lightbox);
    const lbTitle = $('[data-lb-title]', lightbox);
    const lbCap = $('[data-lb-caption]', lightbox);
    const speedBtns = $$('[data-lb-rate]', lightbox);
    const setRate = (r) => {
      lbVideo.playbackRate = r;
      speedBtns.forEach((b) => b.setAttribute('aria-pressed', String(parseFloat(b.dataset.lbRate) === r)));
    };
    speedBtns.forEach((b) => { b.onclick = () => setRate(parseFloat(b.dataset.lbRate)); });

    lbTitle.textContent = title || '';
    lbCap.textContent = caption || '';
    lbVideo.poster = sourceVideo.poster || '';
    lbVideo.src = sourceVideo.currentSrc || sourceVideo.getAttribute('src');
    lbVideo.load();
    const startT = Number.isFinite(sourceVideo.currentTime) ? sourceVideo.currentTime : 0;
    const startR = parseFloat(sourceVideo.dataset.currentRate || sourceVideo.dataset.defaultRate || '1');
    const onMeta = () => {
      if (startT > 0 && startT < lbVideo.duration) lbVideo.currentTime = startT;
      const snapped = [0.25, 0.5, 1, 2].reduce((a, b) => (Math.abs(b - startR) < Math.abs(a - startR) ? b : a));
      setRate(snapped);
      lbVideo.play().catch(() => {});
      lbVideo.removeEventListener('loadedmetadata', onMeta);
    };
    lbVideo.addEventListener('loadedmetadata', onMeta);
    lightbox.showModal();
  }

  if (lightbox) {
    const lbVideo = $('video', lightbox);
    $('[data-lb-close]', lightbox)?.addEventListener('click', () => { lbVideo.pause(); lightbox.close(); });
    lightbox.addEventListener('click', (e) => { if (e.target === lightbox) { lbVideo.pause(); lightbox.close(); } });
    lightbox.addEventListener('close', () => lbVideo.pause());
  }

  /* ---------------- 6. WENHAO INTERACTIVE WARM-ORANGE SVG CHARTS ---------------- */
  const CHARTS = {
    rigidSuite: {
      type: 'bar',
      title: say('Rigid-body analytical accuracy across seven simulators (25 quantities)', '七套刚体仿真器解析力学基准通过数（共 25 项物理量）'),
      caption: say(
        'Count of closed-form quantities within 1% and 5% relative error across 16 analytical mechanics cases. CWS includes the phase-14 patch-friction solver (max error 0.78%).',
        '16 项解析力学测试共 25 个物理量中，相对误差分别落在 1% 与 5% 以内的通过数量（CWS 含阶段 14 面片摩擦修正，最大误差 0.78%）。'
      ),
      source: 'docs/results.md §3.1',
      xLabel: say('Simulator', '仿真器'),
      yLabel: say('Passed (of 25)', '通过项数（共 25）'),
      yDomain: [0, 26],
      categories: ['CWS', 'PyBullet', 'MuJoCo RK4', 'MuJoCo imp.', 'Newton XPBD', 'MuJoCo Warp', 'Newton VBD'],
      series: [
        { name: say('Within 1%', '误差 ≤ 1%'), values: [[0, 25], [1, 21], [2, 19], [3, 17], [4, 15], [5, 15], [6, 14]] },
        { name: say('Within 5%', '误差 ≤ 5%'), values: [[0, 25], [1, 23], [2, 22], [3, 23], [4, 19], [5, 17], [6, 15]] },
      ],
    },
    worldFrames: {
      type: 'bar',
      title: say('Live 720p physics + OptiX path-tracing frame time across 10 bundled worlds (v0.0.19)', '10 个内置世界 720p 实时仿真 + OptiX 路径追踪帧耗时（v0.0.19）'),
      caption: say(
        'RTX 5090 Laptop, warm-cache reopen across 300 frames per world (3.1–6.0 spp). All 20 first-open and reopen checks pass the 41.7 ms (24 Hz) gate; medians stay under 30 ms.',
        'RTX 5090 Laptop 单卡热缓存重开 300 帧实测（3.1–6.0 spp）。全部 10 个世界首开与重开 20 项均通过 41.7 ms（24 Hz）门槛，稳态中位帧耗时均低于 30 ms。'
      ),
      source: 'release-0.0.19/open720.json',
      xLabel: say('Bundled world', '内置世界'),
      yLabel: say('Frame time (ms)', '帧耗时 (ms)'),
      yDomain: [0, 44],
      refLine: { y: 33.3, label: say('30 FPS target (33.3 ms)', '30 FPS 目标线 (33.3 ms)') },
      categories: ['pitch', 'yard', 'blast', 'sandbox', 'terrain', 'cube_slv', 'effects', 'city', 'cube_rm', 'demo'],
      series: [
        { name: say('Median (ms)', '中位数 (ms)'), values: [[0, 16.9], [1, 21.0], [2, 22.2], [3, 22.7], [4, 25.0], [5, 25.5], [6, 26.9], [7, 27.6], [8, 28.3], [9, 29.2]] },
        { name: say('p99 (ms)', 'p99 (ms)'), values: [[0, 23.6], [1, 27.8], [2, 39.4], [3, 33.4], [4, 40.4], [5, 31.7], [6, 35.3], [7, 34.0], [8, 36.1], [9, 35.6]] },
      ],
    },
    kernelSpeed: {
      type: 'bar',
      title: say('Solver & GPU kernel step cost: Reference / prior layout vs. CWS (lower is better)', '关键求解器与 GPU 算子单步耗时对比：基线 vs. CWS（越低越好）'),
      caption: say(
        'Paired GPU measurements across seven workloads: 100k broadphase (Newton SAP), 1k pile (libuipc IPC vs. CWS default), 63k sand MPM (Newton Implicit), 10k patch packing, 1 m cloth (Style3D), 100k sleeping, and one 8.8k-particle liquid substep with the global pressure solve (terrain, v0.0.18 vs. v0.0.19).',
        '七项配对 GPU 实测：10 万箱宽相（对比 Newton SAP）、1,000 箱堆积（对比 libuipc IPC）、6.3 万沙粒（对比 Newton 隐式 MPM）、1 万箱接触打包、1 m 布条（对比 Style3D）、10 万箱休眠，以及含全局压力求解的 8,800 粒子液体单个子步（terrain，v0.0.18 对比 v0.0.19）。'
      ),
      source: 'phase1-efficiency · phase15-ops · desktop-5090 · liquid-perf-r1',
      xLabel: say('Workload', '测试算子'),
      yLabel: say('Time per step / frame (ms)', '耗时 (ms)'),
      yDomain: [0, 32],
      categories: [
        say('Broadph 100k', '宽相 100k'),
        say('Pile 1k', '堆积 1k'),
        say('Sand 63k', '沙柱 63k'),
        say('Pack 10k', '打包 10k'),
        say('Cloth 1m', '布条 1m'),
        say('Sleep 100k', '休眠 100k'),
        say('Liquid 8.8k', '液体 8.8k'),
      ],
      series: [
        { name: say('Reference / Prior', '基线 / 改动前'), values: [[0, 23.0], [1, 22.4], [2, 28.3], [3, 13.12], [4, 11.8], [5, 7.38], [6, 1.40]] },
        { name: say('CWS', 'CWS 实现'), values: [[0, 3.27], [1, 4.3], [2, 5.7], [3, 6.18], [4, 4.8], [5, 2.75], [6, 0.81]] },
      ],
    },
  };

  const NS = 'http://www.w3.org/2000/svg';
  const node = (tag, attrs, parent) => {
    const el = document.createElementNS(NS, tag);
    Object.entries(attrs).forEach(([k, v]) => (k === 'text' ? (el.textContent = v) : el.setAttribute(k, v)));
    if (parent) parent.append(el);
    return el;
  };
  const nice = (lo, hi, count = 4) => {
    const raw = (hi - lo) / count;
    const p = 10 ** Math.floor(Math.log10(raw || 1));
    const a = raw / p;
    const step = (a <= 1 ? 1 : a <= 2 ? 2 : a <= 5 ? 5 : 10) * p;
    const out = [];
    for (let v = Math.ceil(lo / step) * step; v <= hi + step * 0.001; v += step) out.push(Number(v.toPrecision(10)));
    return out;
  };
  const fmtNum = (v) => (Number.isInteger(v) ? String(v) : Number(v.toPrecision(3)).toString());
  const saveFile = (name, text, type) => {
    const u = URL.createObjectURL(new Blob([text], { type }));
    const a = document.createElement('a');
    a.href = u;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(u), 1000);
  };

  function renderChart(root, spec) {
    if (!spec) return;
    const series = spec.series;
    const visible = new Set(series.map((_, i) => i));
    const palette = ['#f27021', '#a85629', '#523525'];

    root.innerHTML =
      `<div class="chart-heading"><h3>${esc(spec.title)}</h3><div class="chart-actions"><button class="soft-button" type="button" data-table aria-pressed="false">${say('Table', '表格')}</button><button class="soft-button" type="button" data-save>SVG</button></div></div>` +
      `<div class="chart-legend"></div><div class="chart-plot"></div><div class="chart-table" hidden></div>` +
      `<p class="chart-caption">${esc(spec.caption)} &middot; ${esc(spec.source)}</p><div class="tooltip" role="status" hidden></div>`;

    const legend = $('.chart-legend', root);
    const plot = $('.chart-plot', root);
    const tableBox = $('.chart-table', root);
    const tip = $('.tooltip', root);

    series.forEach((s, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.setAttribute('aria-pressed', 'true');
      b.innerHTML = `<i style="background:${palette[i % palette.length]}"></i>${esc(s.name)}`;
      b.addEventListener('click', () => {
        if (visible.has(i) && visible.size > 1) visible.delete(i);
        else visible.add(i);
        b.setAttribute('aria-pressed', String(visible.has(i)));
        draw();
      });
      legend.append(b);
    });

    $('[data-table]', root).addEventListener('click', (e) => {
      const showTbl = tableBox.hidden;
      tableBox.hidden = !showTbl;
      plot.hidden = showTbl;
      e.currentTarget.setAttribute('aria-pressed', String(showTbl));
      e.currentTarget.textContent = showTbl ? say('Chart', '图表') : say('Table', '表格');
      if (!showTbl) draw();
    });

    $('[data-save]', root).addEventListener('click', () => {
      const svg = $('svg', plot);
      if (!svg) return;
      const copy = svg.cloneNode(true);
      copy.setAttribute('xmlns', NS);
      copy.setAttribute('width', svg.viewBox.baseVal.width);
      copy.setAttribute('height', svg.viewBox.baseVal.height);
      saveFile(`${root.dataset.chart || 'chart'}.svg`, new XMLSerializer().serializeToString(copy), 'image/svg+xml');
    });

    function drawTable() {
      const active = series.map((s, i) => ({ ...s, i })).filter((s) => visible.has(s.i));
      tableBox.innerHTML =
        `<table class="r-table"><thead><tr><th>${esc(spec.xLabel)}</th>${active.map((s) => `<th class="num">${esc(s.name)}</th>`).join('')}</tr></thead>` +
        `<tbody>${spec.categories
          .map(
            (cat, idx) =>
              `<tr><th>${esc(cat)}</th>${active
                .map((s) => {
                  const pt = s.values.find((v) => v[0] === idx);
                  return `<td class="num">${pt ? esc(fmtNum(pt[1])) : '—'}</td>`;
                })
                .join('')}</tr>`
          )
          .join('')}</tbody></table>`;
    }

    function draw() {
      drawTable();
      if (plot.hidden) return;
      const W = Math.max(300, Math.round(root.clientWidth || 780));
      const H = W < 480 ? 280 : 310;
      const left = 54, right = 18, top = 22, bottom = 58;
      const pw = W - left - right, ph = H - top - bottom;
      plot.innerHTML = '';
      tip.hidden = true;

      const svg = node('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': spec.title, tabindex: '0', class: 'chart-svg' }, plot);
      const cs = getComputedStyle(root);
      const ink = cs.getPropertyValue('--chart-ink').trim();
      const muted = cs.getPropertyValue('--chart-muted').trim();
      const grid = cs.getPropertyValue('--grid').trim();
      const axis = cs.getPropertyValue('--axis').trim();

      const cats = spec.categories;
      const active = series.map((s, i) => ({ ...s, i })).filter((s) => visible.has(s.i));
      const [ymin, ymax] = spec.yDomain;
      const xmin = -0.5, xmax = cats.length - 0.5;
      const X = (v) => left + ((v - xmin) / (xmax - xmin)) * pw;
      const Y = (v) => top + ph - ((v - ymin) / (ymax - ymin)) * ph;

      nice(ymin, ymax, 4).forEach((v) => {
        node('line', { x1: left, x2: W - right, y1: Y(v), y2: Y(v), stroke: grid, 'stroke-width': 1 }, svg);
        node('text', { x: left - 8, y: Y(v) + 4, fill: muted, 'text-anchor': 'end', 'font-size': 12, text: fmtNum(v) }, svg);
      });
      node('line', { x1: left, x2: W - right, y1: top + ph, y2: top + ph, stroke: axis, 'stroke-width': 1.1 }, svg);

      if (spec.refLine) {
        const ry = Y(spec.refLine.y);
        node('line', { x1: left, x2: W - right, y1: ry, y2: ry, stroke: '#523525', 'stroke-width': 1.2, 'stroke-dasharray': '5 4' }, svg);
        node('text', { x: left + 6, y: ry - 6, fill: '#523525', 'text-anchor': 'start', 'font-size': 11.5, 'font-weight': 600, text: spec.refLine.label }, svg);
      }

      cats.forEach((cat, i) => {
        if (W < 480 && cats.length > 7 && i % 2 && i !== cats.length - 1) return;
        const lbl = String(cat);
        const display = W < 540 && lbl.length > 8 ? lbl.slice(0, 7) + '…' : lbl;
        node('text', { x: X(i), y: top + ph + 19, fill: muted, 'text-anchor': 'middle', 'font-size': 11.5, text: display }, svg);
      });
      node('text', { x: left + pw / 2, y: H - 6, fill: ink, 'text-anchor': 'middle', 'font-size': 12.5, text: spec.xLabel }, svg);
      node('text', { x: 15, y: top + ph / 2, transform: `rotate(-90 15 ${top + ph / 2})`, fill: ink, 'text-anchor': 'middle', 'font-size': 12.5, text: spec.yLabel }, svg);

      const groupW = (pw / cats.length) * 0.72;
      const bw = groupW / active.length;
      const marks = node('g', {}, svg);
      active.forEach((s, si) => {
        const fill = palette[s.i % palette.length];
        s.values.forEach(([idx, val]) => {
          const x = X(idx) - groupW / 2 + si * bw;
          const y = Y(val);
          const h = Math.max(1, Y(0) - y);
          node('rect', { x, y, width: Math.max(2, bw - 3), height: h, fill, rx: 2 }, marks);
        });
      });

      const guide = node('line', { x1: 0, x2: 0, y1: top, y2: top + ph, stroke: axis, 'stroke-width': 1, 'stroke-dasharray': '3 4', visibility: 'hidden' }, svg);
      const showIdx = (idx, clientX, clientY) => {
        const clamped = Math.max(0, Math.min(cats.length - 1, idx));
        guide.setAttribute('x1', X(clamped));
        guide.setAttribute('x2', X(clamped));
        guide.setAttribute('visibility', 'visible');
        tip.innerHTML =
          `<strong>${esc(cats[clamped])}</strong>` +
          active
            .map((s) => {
              const pt = s.values.find((v) => v[0] === clamped);
              return `<div>${esc(s.name)}: ${pt ? esc(fmtNum(pt[1])) : '—'}</div>`;
            })
            .join('');
        tip.hidden = false;
        const r = root.getBoundingClientRect();
        tip.style.left = Math.max(4, Math.min(clientX - r.left + 12, W - tip.offsetWidth - 6)) + 'px';
        tip.style.top = Math.max(0, clientY - r.top - tip.offsetHeight - 12) + 'px';
      };

      svg.addEventListener('pointermove', (e) => {
        const r = svg.getBoundingClientRect();
        const sx = ((e.clientX - r.left) * W) / r.width;
        const idx = Math.round(xmin + ((sx - left) / pw) * (xmax - xmin));
        showIdx(idx, e.clientX, e.clientY);
      });
      svg.addEventListener('pointerleave', () => {
        tip.hidden = true;
        guide.setAttribute('visibility', 'hidden');
      });
    }

    if ('ResizeObserver' in window) new ResizeObserver(draw).observe(root);
    draw();
  }

  const ready = document.fonts?.ready || Promise.resolve();
  ready.then(() => {
    $$('[data-chart]').forEach((el) => renderChart(el, CHARTS[el.dataset.chart]));
  });
})();
