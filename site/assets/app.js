/* ==========================================================================
   2027 AI 村晚 — 单页交互（无依赖）
   - 倒计时永远按北京时间（UTC+08:00）的明确时刻计算；页面显示只是提示，
     投稿资格只认 GitHub 服务器记录的 PR created_at。
   - 公开队列仅从仓库 review/queue.json 读取；读不到就老实退回静态说明，
     绝不在前端编造报名数字。
   - 纯函数通过 module.exports 暴露，方便离线单元测试。
   ========================================================================== */
(function (root) {
  "use strict";

  var REPO = "https://github.com/kanghelyu/open-gala-2027";
  var STATUS_URL = REPO + "/blob/main/review/STATUS.md";
  var SUBMIT_URL = REPO + "/new/main?filename=submissions%2Fmy-login.yml";
  var QUEUE_URL = "https://raw.githubusercontent.com/kanghelyu/open-gala-2027/main/review/queue.json";
  var CAPACITY = 120;
  var QUEUE_REFRESH_MS = 5 * 60 * 1000;

  // 全部是带明确偏移量的绝对时刻，不依赖访问者的本地时区或设备时钟格式。
  var T = {
    open: Date.parse("2026-12-20T00:00:00+08:00"),
    deadline: Date.parse("2027-01-09T23:59:59+08:00"),
    review: Date.parse("2027-01-10T00:00:00+08:00"),
    publish: Date.parse("2027-02-03T00:00:00+08:00"),
    screening: Date.parse("2027-02-05T20:00:00+08:00"),
    screeningEnd: Date.parse("2027-02-06T00:00:00+08:00")
  };

  var POST_DEADLINE_JOIN_NOTE =
    "征稿已于 2027-01-09 23:59:59（北京时间）截止，不再接收新报名。冻结名单与评审进度见 review/queue.json 与 review/STATUS.md。";

  /**
   * 根据绝对毫秒时间返回页面所处阶段、倒计时目标与相应文案。
   * 截止时刻本身（含 23:59:59）仍算征稿中；下一毫秒起为已截止。
   */
  function getPhase(nowMs) {
    var now = typeof nowMs === "number" && isFinite(nowMs) ? nowMs : Date.now();

    if (now < T.open) {
      return {
        key: "upcoming",
        tag: "即将开启",
        label: "距征稿开启 · 2026.12.20 00:00（北京时间）",
        target: T.open,
        note: "征稿将于 2026-12-20 00:00（北京时间）开启。",
        top: "即将开启 · 2026.12.20 00:00（北京时间）",
        seal: "即将开启",
        ticketProgram: "等你开锅",
        cta: null,
        joinNote: null
      };
    }
    if (now <= T.deadline) {
      return {
        key: "open",
        tag: "征稿中",
        label: "距征稿截止 · 2027.01.09 23:59:59（北京时间，含此秒）",
        target: T.deadline,
        note: "征稿进行中。截止时间为 2027-01-09 23:59:59（北京时间）；资格只看 PR 的服务器 created_at，而不是本机时间或工作流运行时间。",
        top: "公开征稿中 · 2026.12.20 — 2027.01.09 23:59:59（北京时间）",
        seal: "征稿中",
        ticketProgram: "还差一个你",
        cta: null,
        joinNote: null
      };
    }
    if (now < T.review) {
      return {
        key: "review_wait",
        tag: "已截止",
        label: "距开始评审 · 2027.01.10 00:00（北京时间）",
        target: T.review,
        note: "征稿已截止，等待 2027-01-10 00:00（北京时间）开审。迟到的 PR 不补录；资格边界仍是服务器 created_at。",
        top: "已截止 · 等待 2027.01.10 00:00 开审",
        seal: "已截止",
        ticketProgram: "等评审开席",
        cta: { href: STATUS_URL, label: "看评审进度" },
        joinNote: POST_DEADLINE_JOIN_NOTE
      };
    }
    if (now < T.publish) {
      return {
        key: "reviewing",
        tag: "评审中",
        label: "距 2/3 公布 · 2027.02.03（北京时间）",
        target: T.publish,
        note: "征稿已截止，评审进行中。正式节目单与评分卡将于 2027-02-03 公布；以仓库公告为准。",
        top: "评审中 · 2027.02.03 公布节目单",
        seal: "评审中",
        ticketProgram: "评审进行中",
        cta: { href: STATUS_URL, label: "看评审进度" },
        joinNote: POST_DEADLINE_JOIN_NOTE
      };
    }
    if (now < T.screening) {
      return {
        key: "published",
        tag: "待看仓库公告",
        label: "距线上放映 · 2027.02.05 20:00（北京时间）",
        target: T.screening,
        note: "原计划 2027-02-03 公布节目单与评分卡；是否已公布请以 review/STATUS.md 的仓库公告为准。线上放映：2027-02-05 20:00（北京时间）。",
        top: "2027.02.05 20:00 线上放映 · 节目单以仓库公告为准",
        seal: "等公告",
        ticketProgram: "以仓库公告为准",
        cta: { href: STATUS_URL, label: "看仓库公告" },
        joinNote:
          "2027 AI 村晚原计划 2027-02-03 公布节目单与评分卡，请以 review/STATUS.md 的仓库公告为准；线上放映 2027-02-05 20:00（北京时间）。"
      };
    }
    if (now < T.screeningEnd) {
      return {
        key: "live",
        tag: "正在放映",
        label: "2027 AI 村晚 · 线上放映进行中",
        target: null,
        note: "四小时线上放映进行中。节目单、评分卡与回放信息见仓库公告。",
        top: "正在放映 · 2027.02.05 20:00 线上见",
        seal: "放映中",
        ticketProgram: "四小时正在放映",
        cta: { href: STATUS_URL, label: "看节目单与回放" },
        joinNote:
          "四小时线上放映进行中。节目单、评分卡与回放信息见 review/STATUS.md；感谢每一个认真做节目、认真看节目的人。"
      };
    }
    return {
      key: "screened",
      tag: "已放映",
      label: "2027 AI 村晚已放映 · 感谢参与",
      target: null,
      note: "四小时已交出。感谢每一个认真做节目、认真看节目的人。",
      top: "2027.02.05 已放映 · 感谢参与",
      seal: "已放映",
      ticketProgram: "四小时已放映",
      cta: { href: STATUS_URL, label: "看节目单与回放" },
      joinNote:
        "2027 AI 村晚已放映。正式节目单、评分卡与回放信息见 review/STATUS.md。感谢每一个认真做节目的人。"
    };
  }

  /**
   * 把剩余毫秒格式化为天/时/分/秒（向下取整到秒，永不为负）。
   */
  function formatRemaining(ms) {
    var total = Math.max(0, Math.floor((isFinite(ms) ? ms : 0) / 1000));
    var days = Math.floor(total / 86400);
    var hours = Math.floor((total % 86400) / 3600);
    var minutes = Math.floor((total % 3600) / 60);
    var seconds = total % 60;
    function pad(n) {
      return n < 10 ? "0" + n : String(n);
    }
    return {
      days: pad(days),
      hours: pad(hours),
      minutes: pad(minutes),
      seconds: pad(seconds),
      totalSeconds: total
    };
  }

  /**
   * 返回北京时间 "MM/DD HH:mm"，用于显示最近一次队列同步时间。
   * 不依赖页面访问者的本地时区。
   */
  function formatShanghai(ms) {
    try {
      var formatter = new Intl.DateTimeFormat("en-GB", {
        timeZone: "Asia/Shanghai",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        hourCycle: "h23"
      });
      var parts = formatter.formatToParts(new Date(ms));
      var map = {};
      for (var i = 0; i < parts.length; i += 1) {
        map[parts[i].type] = parts[i].value;
      }
      if (!map.month || !map.day || !map.hour || !map.minute) return "";
      return map.month + "/" + map.day + " " + map.hour + ":" + map.minute;
    } catch (err) {
      return "";
    }
  }

  function nonNegativeInt(value) {
    if (typeof value !== "number" || !isFinite(value)) return null;
    if (value < 0 || Math.floor(value) !== value) return null;
    return value;
  }

  function normalizeQueue(raw) {
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
    var counts = raw.counts;
    if (!counts || typeof counts !== "object" || Array.isArray(counts)) return null;
    var entered = nonNegativeInt(counts.entered_review_count);
    var waitlist = nonNegativeInt(counts.waitlist_count);
    if (entered === null || waitlist === null) return null;
    var capacity = nonNegativeInt(raw.capacity);
    if (capacity === null || capacity < 1 || capacity > CAPACITY) capacity = CAPACITY;
    return {
      status: typeof raw.status === "string" ? raw.status : "",
      entered: entered,
      waitlist: waitlist,
      capacity: capacity
    };
  }

  /**
   * 将 review/queue.json 转成前端状态文案。结构不认识时返回 null，
   * 由调用方退回「以仓库文件为准」的静态说明。
   */
  function queueCopy(raw, nowMs) {
    var q = normalizeQueue(raw);
    if (!q) return null;

    var phase = getPhase(nowMs === undefined ? Date.now() : nowMs);

    if (q.status === "intake_open") {
      if (phase.key === "upcoming") {
        return {
          stateText: "即将开启 · 尚未冻结",
          detail: "2026-12-20 00:00（北京时间）开启征稿；当前不是实时报名计数。",
          dotState: "open"
        };
      }
      if (phase.key === "open") {
        return {
          stateText: "征稿中 · 尚未冻结",
          detail: "尚未冻结：当前不是实时报名计数。首批正式名单将在 2027-01-10 00:00（北京时间）冻结后公开。",
          dotState: "open"
        };
      }
      return {
        stateText: "已截止 · 待冻结",
        detail: "征稿已截止，冻结名单尚未生成；已创建的 PR 仍按服务器 created_at 判定资格，迟到件不补录。",
        dotState: "frozen"
      };
    }

    if (q.status === "frozen" || q.status === "frozen_empty") {
      if (q.status === "frozen_empty" || (q.entered === 0 && q.waitlist === 0)) {
        return {
          stateText: "已冻结 · 本轮无有效报名",
          detail: "没有有效报名进入评审；后续安排以 2027-02-03 公告为准，不补录迟到投稿。",
          dotState: "frozen"
        };
      }
      var stateText;
      if (phase.key === "review_wait") {
        stateText = "已截止 · 冻结名单已生成";
      } else if (phase.key === "reviewing") {
        stateText = "已冻结 · 评审中";
      } else if (phase.key === "published") {
        stateText = "已冻结 · 待看仓库公告";
      } else if (phase.key === "live") {
        stateText = "已冻结 · 正在放映";
      } else if (phase.key === "screened") {
        stateText = "已冻结 · 已放映";
      } else {
        stateText = "已冻结";
      }
      return {
        stateText: stateText,
        detail:
          "进入评审 " +
          q.entered +
          " / " +
          q.capacity +
          " 份 · 候补 " +
          q.waitlist +
          " 份。无效、关闭、迟到与超出容量的投稿不占名额。",
        dotState: "frozen"
      };
    }

    return null;
  }

  /**
   * 尚未读取到 queue.json（或它仍是初始占位）时，按时间阶段给出的诚实说明。
   */
  function placeholderQueueCopy(nowMs) {
    var phase = getPhase(nowMs === undefined ? Date.now() : nowMs);
    if (phase.key === "upcoming") {
      return {
        stateText: "即将开启 · 尚未冻结",
        detail: "2026-12-20 00:00（北京时间）开启征稿；当前不是实时报名计数。",
        dotState: "open"
      };
    }
    if (phase.key === "open") {
      return {
        stateText: "征稿中 · 尚未冻结",
        detail: "尚未冻结：当前不是实时报名计数。首批正式名单将在 2027-01-10 00:00（北京时间）冻结后公开。",
        dotState: "open"
      };
    }
    if (phase.key === "review_wait") {
      return {
        stateText: "已截止 · 待冻结",
        detail: "征稿已截止，等待受信任工作流生成冻结名单；已创建的 PR 仍按服务器 created_at 判定资格。",
        dotState: "frozen"
      };
    }
    if (phase.key === "reviewing") {
      return {
        stateText: "评审中 · 名单见仓库",
        detail: "冻结名单待同步；请打开 review/queue.json 与 STATUS.md 查看。不会补录迟到投稿。",
        dotState: "frozen"
      };
    }
    if (phase.key === "published") {
      return {
        stateText: "已冻结 · 节目单以仓库公告为准",
        detail: "公开队列与节目单以 review/queue.json 和仓库公告为准。",
        dotState: "frozen"
      };
    }
    if (phase.key === "live") {
      return {
        stateText: "正在放映 · 见仓库",
        detail: "公开队列与节目单以 review/queue.json 和仓库公告为准。",
        dotState: "frozen"
      };
    }
    return {
      stateText: "已放映 · 感谢参与",
      detail: "公开记录以 review/queue.json 与仓库公告为准。",
      dotState: "frozen"
    };
  }

  /**
   * queue.json 读取失败、格式不兼容或尚未部署时使用；不会显示任何虚构计数。
   */
  function fallbackQueueCopy(nowMs, reason) {
    var phase = getPhase(nowMs === undefined ? Date.now() : nowMs);
    var labels = {
      upcoming: "尚未开启 · 队列待同步",
      open: "征稿中 · 队列待同步",
      review_wait: "已截止 · 待冻结",
      reviewing: "评审中 · 名单见仓库",
      published: "已冻结 · 节目单以仓库公告为准",
      live: "正在放映 · 见仓库",
      screened: "已放映 · 感谢参与"
    };
    var detail =
      reason === "invalid"
        ? "公开队列文件格式待更新；请打开 review/queue.json 与 STATUS.md 查看最新状态。"
        : "未能读取公开队列（网络或缓存原因）；请打开 review/queue.json 与 STATUS.md 查看最新状态。";
    return {
      stateText: labels[phase.key] || "状态请以仓库为准",
      detail: detail,
      dotState: phase.key === "upcoming" || phase.key === "open" ? "open" : "unknown"
    };
  }

  var api = {
    T: T,
    CAPACITY: CAPACITY,
    QUEUE_URL: QUEUE_URL,
    getPhase: getPhase,
    formatRemaining: formatRemaining,
    formatShanghai: formatShanghai,
    normalizeQueue: normalizeQueue,
    queueCopy: queueCopy,
    placeholderQueueCopy: placeholderQueueCopy,
    fallbackQueueCopy: fallbackQueueCopy
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.GalaApp = api;
  }

  if (typeof document === "undefined") {
    return;
  }

  // ------------------------------- DOM wiring -------------------------------

  var els = {};
  var lastPhaseKey = null;
  var lastQueueKey = null;
  var queueState = { kind: "placeholder", raw: null };
  var queueInFlight = false;

  function byId(id) {
    return document.getElementById(id);
  }

  function setText(el, text) {
    if (el && el.textContent !== text) {
      el.textContent = text;
    }
  }

  function setCtaLabel(el, label) {
    if (!el || el.getAttribute("data-cta-label") === label) return;
    var arrow = el.querySelector('span[aria-hidden="true"]');
    el.textContent = label + " ";
    if (!arrow) {
      arrow = document.createElement("span");
      arrow.setAttribute("aria-hidden", "true");
      arrow.textContent = "↗";
    }
    el.appendChild(arrow);
    el.setAttribute("data-cta-label", label);
  }

  function applyPhaseChrome(phase) {
    setText(els.clockTag, phase.tag);
    setText(els.countLabel, phase.label);
    setText(els.note, phase.note);
    setText(els.topStatus, phase.top);
    setText(els.sealText, phase.seal);
    setText(els.ticketProgram, phase.ticketProgram);

    // 截止后不再把主按钮指向「新建报名表」；所有主 CTA 改指公开的评审/节目单状态页。
    if (phase.cta) {
      [els.headerCta, els.heroCta, els.submitCta, els.joinCta].forEach(function (el) {
        if (!el) return;
        el.setAttribute("href", phase.cta.href);
        setCtaLabel(el, phase.cta.label);
      });
      setText(els.joinNote, phase.joinNote || "");
    }
  }

  function renderQueue(phase, nowMs) {
    var copy;
    if (queueState.kind === "ok") {
      copy = queueCopy(queueState.raw, nowMs) || fallbackQueueCopy(nowMs, "invalid");
    } else if (queueState.kind === "placeholder") {
      copy = placeholderQueueCopy(nowMs);
    } else {
      copy = fallbackQueueCopy(nowMs);
    }
    var key = copy.stateText + "\n" + copy.detail + "\n" + copy.dotState;
    if (key === lastQueueKey) return;
    lastQueueKey = key;
    setText(els.queueStatus, copy.stateText);
    setText(els.queueDetail, copy.detail);
    if (els.queueDot) {
      els.queueDot.setAttribute("data-state", copy.dotState);
    }
  }

  function tick() {
    var now = Date.now();
    var phase = getPhase(now);
    var remainingMs = phase.target === null ? 0 : Math.max(0, phase.target - now);
    var parts = formatRemaining(remainingMs);
    setText(els.days, parts.days);
    setText(els.hours, parts.hours);
    setText(els.mins, parts.minutes);
    setText(els.secs, parts.seconds);

    if (lastPhaseKey !== phase.key) {
      lastPhaseKey = phase.key;
      applyPhaseChrome(phase);
    }
    renderQueue(phase, now);
  }

  function loadQueue() {
    if (queueInFlight || typeof fetch !== "function") {
      if (typeof fetch !== "function" && queueState.kind === "placeholder") {
        queueState = { kind: "error", raw: null };
        if (els.queueUpdated) els.queueUpdated.textContent = "无法在线同步 · 以仓库文件为准";
        renderQueue(getPhase(Date.now()), Date.now());
      }
      return;
    }
    queueInFlight = true;
    fetch(QUEUE_URL + "?t=" + Date.now(), {
      method: "GET",
      cache: "no-store",
      credentials: "omit",
      headers: { Accept: "application/json" }
    })
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      })
      .then(function (raw) {
        // 结构不认识就当作同步失败处理，保留「以仓库文件为准」。
        if (!queueCopy(raw, Date.now())) throw new Error("unexpected queue shape");
        queueState = { kind: "ok", raw: raw };
        var stamp = formatShanghai(Date.now());
        if (els.queueUpdated) {
          els.queueUpdated.textContent = stamp ? "已同步 " + stamp + "（北京时间）" : "已同步（北京时间）";
        }
        renderQueue(getPhase(Date.now()), Date.now());
      })
      .catch(function () {
        var hadData = queueState.kind === "ok";
        if (!hadData) queueState = { kind: "error", raw: null };
        if (els.queueUpdated) {
          els.queueUpdated.textContent = hadData
            ? "刷新失败 · 显示上次同步"
            : "同步失败 · 以仓库文件为准";
        }
        renderQueue(getPhase(Date.now()), Date.now());
      })
      .then(function () {
        queueInFlight = false;
      });
  }

  function init() {
    els = {
      days: byId("cd-days"),
      hours: byId("cd-hours"),
      mins: byId("cd-mins"),
      secs: byId("cd-secs"),
      clockTag: byId("clock-tag"),
      countLabel: byId("count-label"),
      note: byId("countdown-note"),
      topStatus: byId("top-status"),
      sealText: byId("seal-text"),
      ticketProgram: byId("ticket-program"),
      headerCta: byId("header-cta"),
      heroCta: byId("hero-cta"),
      submitCta: byId("submit-cta"),
      joinCta: byId("join-cta"),
      joinNote: byId("join-note"),
      queueStatus: byId("queue-status"),
      queueDetail: byId("queue-detail"),
      queueDot: byId("queue-dot"),
      queueUpdated: byId("queue-updated")
    };
    if (!els.days || !els.hours || !els.mins || !els.secs) return;

    tick();
    // 对齐到下一整秒启动；之后每秒重算，避免使用会漂移的简单累加。
    var delay = 1000 - (Date.now() % 1000);
    setTimeout(function () {
      tick();
      setInterval(tick, 1000);
    }, delay);

    loadQueue();
    setInterval(loadQueue, QUEUE_REFRESH_MS);
    if (typeof document.addEventListener === "function" && typeof document.hidden !== "undefined") {
      document.addEventListener("visibilitychange", function () {
        if (!document.hidden) {
          tick();
          loadQueue();
        }
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})(typeof window !== "undefined" ? window : undefined);
