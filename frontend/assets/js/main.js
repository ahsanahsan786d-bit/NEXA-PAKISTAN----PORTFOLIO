/* global PortfolioAPI, gsap, ScrollTrigger */

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("year").textContent = new Date().getFullYear();

  /* ---------- loader ---------- */
  window.addEventListener("load", () => {
    setTimeout(() => document.getElementById("loader").classList.add("done"), 700);
  });

  /* ---------- custom cursor ---------- */
  const dot = document.querySelector(".cursor-dot");
  const ring = document.querySelector(".cursor-ring");
  let mx = 0, my = 0, rx = 0, ry = 0;
  window.addEventListener("mousemove", (e) => {
    mx = e.clientX; my = e.clientY;
    dot.style.left = mx + "px"; dot.style.top = my + "px";
  });
  (function animRing() {
    rx += (mx - rx) * 0.16; ry += (my - ry) * 0.16;
    ring.style.left = rx + "px"; ring.style.top = ry + "px";
    requestAnimationFrame(animRing);
  })();
  function bindHoverTargets() {
    document.querySelectorAll("a,button,.project-card,input,textarea").forEach((el) => {
      el.addEventListener("mouseenter", () => ring.classList.add("hovering"));
      el.addEventListener("mouseleave", () => ring.classList.remove("hovering"));
    });
  }

  /* ---------- magnetic buttons ---------- */
  function bindMagneticButtons() {
    document.querySelectorAll(".btn").forEach((btn) => {
      if (btn.dataset.magnetic) return;
      btn.dataset.magnetic = "true";
      const strength = 18;
      btn.addEventListener("mousemove", (e) => {
        const r = btn.getBoundingClientRect();
        const x = e.clientX - r.left - r.width / 2;
        const y = e.clientY - r.top - r.height / 2;
        btn.style.transform = `translate(${(x / r.width) * strength}px, ${(y / r.height) * strength}px)`;
      });
      btn.addEventListener("mouseleave", () => { btn.style.transform = "translate(0, 0)"; });
    });
  }
  bindMagneticButtons();

  /* ---------- scroll progress + header + back to top ---------- */
  const header = document.getElementById("site-header");
  const progress = document.getElementById("progress");
  const backBtn = document.getElementById("back-to-top");
  window.addEventListener("scroll", () => {
    const h = document.documentElement;
    const pct = (h.scrollTop) / (h.scrollHeight - h.clientHeight) * 100;
    progress.style.width = pct + "%";
    header.classList.toggle("scrolled", h.scrollTop > 10);
    backBtn.classList.toggle("show", h.scrollTop > 600);
  });
  backBtn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

  /* ---------- theme toggle ---------- */
  const themeBtn = document.getElementById("theme-toggle");
  const root = document.documentElement;
  function setTheme(t) {
    root.setAttribute("data-theme", t);
    localStorage.setItem("theme", t);
    themeBtn.textContent = t === "light" ? "◑" : "◐";
  }
  setTheme(localStorage.getItem("theme") || "dark");
  themeBtn.addEventListener("click", () => setTheme(root.getAttribute("data-theme") === "light" ? "dark" : "light"));

  /* ---------- hero canvas particles ---------- */
  const canvas = document.getElementById("hero-canvas");
  const ctx = canvas.getContext("2d");
  let particles = [];
  function resizeCanvas() {
    canvas.width = canvas.offsetWidth; canvas.height = canvas.offsetHeight;
    const count = Math.min(70, Math.floor(canvas.width / 18));
    particles = Array.from({ length: count }, () => ({
      x: Math.random() * canvas.width, y: Math.random() * canvas.height,
      vx: (Math.random() - 0.5) * 0.25, vy: (Math.random() - 0.5) * 0.25, r: Math.random() * 1.6 + 0.4,
    }));
  }
  function getTealColor() {
    return getComputedStyle(document.documentElement).getPropertyValue("--teal-bright").trim();
  }
  function drawParticles() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const col = getTealColor();
    particles.forEach((p) => {
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > canvas.width) p.vx *= -1;
      if (p.y < 0 || p.y > canvas.height) p.vy *= -1;
    });
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const a = particles[i], b = particles[j];
        const d = Math.hypot(a.x - b.x, a.y - b.y);
        if (d < 120) {
          ctx.strokeStyle = col; ctx.globalAlpha = (1 - d / 120) * 0.15;
          ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
        }
      }
    }
    ctx.globalAlpha = 0.55;
    particles.forEach((p) => { ctx.fillStyle = col; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill(); });
    ctx.globalAlpha = 1;
    requestAnimationFrame(drawParticles);
  }
  resizeCanvas(); drawParticles();
  window.addEventListener("resize", resizeCanvas);

  /* ---------- card tilt ---------- */
  const tiltCard = document.getElementById("tilt-card");
  tiltCard.addEventListener("mousemove", (e) => {
    const r = tiltCard.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5;
    const y = (e.clientY - r.top) / r.height - 0.5;
    tiltCard.style.transform = `perspective(600px) rotateX(${y * -10}deg) rotateY(${x * 10}deg)`;
  });
  tiltCard.addEventListener("mouseleave", () => (tiltCard.style.transform = "perspective(600px) rotateX(0) rotateY(0)"));

  /* ---------- mobile menu ---------- */
  document.getElementById("hamburger").addEventListener("click", () => {
    const nav = document.getElementById("nav-links");
    const open = nav.style.display === "flex";
    nav.style.cssText += `position:fixed; top:70px; left:20px; right:20px; background:var(--panel); border:1px solid var(--line-strong); border-radius:14px; flex-direction:column; padding:14px; gap:6px; display:${open ? "none" : "flex"};`;
  });

  /* ---------- reveal + counters + bars (re-run after dynamic content mounts) ---------- */
  const gsapAvailable = () => typeof window.gsap !== "undefined" && typeof window.ScrollTrigger !== "undefined";

  function revealEverythingWithoutGsap() {
    // Fallback for when the GSAP CDN is blocked (ad blockers, strict corporate
    // firewalls, offline dev, CDN outage). Content must NEVER stay permanently
    // hidden just because a third-party animation script failed to load.
    document.querySelectorAll(".reveal").forEach((el) => {
      el.style.opacity = "1";
      el.style.transform = "none";
    });
    document.querySelectorAll("[data-count]").forEach((el) => { el.textContent = el.dataset.count; });
    document.querySelectorAll(".bar-fill").forEach((el) => { el.style.width = el.dataset.w + "%"; });
  }

  function initScrollFx() {
    if (!gsapAvailable()) {
      console.warn("GSAP failed to load (CDN blocked?) — showing content without scroll animations.");
      revealEverythingWithoutGsap();
      return;
    }
    gsap.registerPlugin(ScrollTrigger);
    ScrollTrigger.getAll().forEach((t) => t.kill());

    gsap.utils.toArray(".reveal").forEach((el) => {
      gsap.set(el, { opacity: 0, y: 36 });
      gsap.to(el, { opacity: 1, y: 0, duration: 0.9, ease: "power3.out", scrollTrigger: { trigger: el, start: "top 85%" } });
    });
    gsap.utils.toArray(".hero-title .line").forEach((el, i) => {
      gsap.from(el, { yPercent: 120, duration: 0.9, delay: 0.3 + i * 0.12, ease: "power4.out" });
    });
    document.querySelectorAll("[data-count]").forEach((el) => {
      const target = parseInt(el.dataset.count, 10);
      ScrollTrigger.create({
        trigger: el, start: "top 90%", once: true,
        onEnter: () => {
          let cur = 0; const step = Math.max(1, target / 40);
          const t = setInterval(() => { cur += step; if (cur >= target) { cur = target; clearInterval(t); } el.textContent = Math.round(cur); }, 25);
        },
      });
    });
    document.querySelectorAll(".bar-fill").forEach((el) => {
      ScrollTrigger.create({ trigger: el, start: "top 92%", once: true, onEnter: () => { el.style.width = el.dataset.w + "%"; } });
    });
    bindHoverTargets();
  }

  const esc = (s) => (s == null ? "" : String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])));

  /* ================= HERO / PROFILE ================= */
  async function renderProfile() {
    try {
      const p = await PortfolioAPI.getProfile();
      document.title = `${p.full_name} — ${p.role_title}`;
      document.querySelectorAll("[data-field='full_name']").forEach((el) => (el.textContent = p.full_name));
      document.querySelectorAll("[data-field='role_title']").forEach((el) => (el.textContent = p.role_title));
      document.querySelectorAll("[data-field='tagline']").forEach((el) => (el.textContent = p.tagline || ""));
      document.querySelectorAll("[data-field='bio']").forEach((el) => (el.textContent = p.bio || ""));
      document.querySelectorAll("[data-field='location']").forEach((el) => (el.textContent = p.location || ""));

      const emailLink = document.getElementById("contact-email-link");
      if (emailLink && p.email) { emailLink.textContent = p.email; emailLink.href = `mailto:${p.email}`; }
      const liLink = document.getElementById("contact-linkedin-link");
      if (liLink && p.linkedin_url) { liLink.href = p.linkedin_url; liLink.textContent = "/in/" + p.linkedin_url.split("/in/")[1]?.replace(/\/$/, "") || p.linkedin_url; }

      const yearsEl = document.querySelector("[data-count='years']");
      if (yearsEl) yearsEl.dataset.count = p.years_experience ?? 1;

      const avatarWrap = document.getElementById("avatar-slot");
      if (avatarWrap) {
        avatarWrap.innerHTML = p.avatar_url
          ? `<img src="${esc(p.avatar_url)}" alt="Portrait of ${esc(p.full_name)}" width="120" height="120" loading="eager" decoding="async">`
          : `<span>${esc((p.full_name || "").split(" ").map((w) => w[0]).slice(0, 2).join(""))}</span>`;
      }

      const resumeBtn = document.getElementById("resume-btn");
      if (resumeBtn) {
        if (p.resume_url) { resumeBtn.href = p.resume_url; resumeBtn.style.display = "inline-flex"; }
        else resumeBtn.style.display = "none";
      }

      const availEl = document.getElementById("availability-text");
      if (availEl) availEl.textContent = p.available_for_work ? "AVAILABLE FOR FREELANCE & FULL-TIME WORK" : "CURRENTLY NOT TAKING NEW WORK";
    } catch (err) {
      console.warn("Profile not loaded:", err);
    }
  }

  /* ================= SKILLS ================= */
  async function renderSkills() {
    const grid = document.getElementById("skills-grid");
    try {
      const data = await PortfolioAPI.getSkills();
      const categories = Object.keys(data.categories);
      if (!categories.length) { grid.innerHTML = `<p class="state-msg">No skills added yet.</p>`; return; }
      grid.innerHTML = categories
        .map((cat) => {
          const items = data.categories[cat];
          const bars = items
            .map((s) => `
              <div class="bar-row">
                <div class="bar-label"><span>${esc(s.name)}</span><span>${s.proficiency}%</span></div>
                <div class="bar-track"><div class="bar-fill" data-w="${s.proficiency}"></div></div>
              </div>`)
            .join("");
          return `
            <div class="skill-card reveal">
              <h4><span class="ic"></span>${esc(cat)}</h4>
              <p class="desc">// ${items.length} skill${items.length === 1 ? "" : "s"}</p>
              ${bars}
            </div>`;
        })
        .join("");
    } catch (err) {
      grid.innerHTML = `<p class="state-msg error">Couldn't load skills right now.</p>`;
    }
  }

  /* ================= PROJECTS ================= */
  let allProjects = [];
  function projectCardHtml(p) {
    const stack = (p.tech_stack || []).map((t) => `<span>${esc(t)}</span>`).join("");
    const features = (p.features || []).map((f) => `<li>${esc(f)}</li>`).join("");
    const media = p.image_url
      ? `<img src="${esc(p.image_url)}" alt="Screenshot of ${esc(p.title)}" loading="lazy" decoding="async">`
      : `<span class="placeholder-label">No preview image yet</span>`;
    const liveLink = p.live_url ? `<a href="${esc(p.live_url)}" target="_blank" rel="noopener">↗ Live demo</a>` : "";
    const ghLink = p.github_url ? `<a href="${esc(p.github_url)}" target="_blank" rel="noopener">⌥ GitHub</a>` : "";
    const detailRows = [
      ["Problem", p.problem], ["Solution", p.solution],
      ["Architecture", p.architecture], ["Challenges", p.challenges], ["Results", p.results],
    ]
      .filter(([, v]) => v)
      .map(([label, v]) => `<div class="pd-row"><b>${label}</b><p>${esc(v)}</p></div>`)
      .join("");
    const featuresRow = features ? `<div class="pd-row"><b>Features</b><ul>${features}</ul></div>` : "";

    return `
      <article class="project-card reveal" data-id="${p.id}">
        <div class="project-media">${media}<span class="tag-float mono">${esc(p.category)}</span></div>
        <div class="project-body">
          <h4 class="display">${esc(p.title)}</h4>
          <p>${esc(p.summary)}</p>
          <div class="project-stack">${stack}</div>
          <div class="project-links">
            ${liveLink}${ghLink}
            ${detailRows || featuresRow ? `<span class="expand mono">expand ▾</span>` : ""}
          </div>
        </div>
        ${detailRows || featuresRow ? `<div class="project-detail"><div class="project-detail-inner">${detailRows}${featuresRow}</div></div>` : ""}
      </article>`;
  }

  function bindProjectCardEvents() {
    document.querySelectorAll(".project-card").forEach((card) => {
      card.addEventListener("click", (e) => {
        if (e.target.closest("a")) return;
        if (!card.querySelector(".project-detail")) return;
        card.classList.toggle("open");
        const exp = card.querySelector(".expand");
        if (exp) exp.textContent = card.classList.contains("open") ? "collapse ▴" : "expand ▾";
      });
    });
  }

  async function renderProjects(category) {
    const grid = document.getElementById("projects-grid");
    grid.innerHTML = `<div class="skeleton" style="height:340px;"></div><div class="skeleton" style="height:340px;"></div>`;
    try {
      const list = category && category !== "All" ? allProjects.filter((p) => p.category === category) : allProjects;
      if (!list.length) { grid.innerHTML = `<p class="state-msg">No projects in this category yet.</p>`; return; }
      grid.innerHTML = list.map(projectCardHtml).join("");
      bindProjectCardEvents();
      initScrollFx();
    } catch (err) {
      grid.innerHTML = `<p class="state-msg error">Couldn't load projects right now.</p>`;
    }
  }

  async function initProjects() {
    try {
      allProjects = await PortfolioAPI.getProjects();
      const categories = ["All", ...new Set(allProjects.map((p) => p.category))];
      const filterWrap = document.getElementById("project-filters");
      filterWrap.innerHTML = categories
        .map((c, i) => `<button class="filter-btn${i === 0 ? " active" : ""}" data-cat="${esc(c)}">${esc(c)}</button>`)
        .join("");
      filterWrap.querySelectorAll(".filter-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          filterWrap.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
          btn.classList.add("active");
          renderProjects(btn.dataset.cat);
        });
      });
      renderProjects("All");
    } catch (err) {
      document.getElementById("projects-grid").innerHTML = `<p class="state-msg error">Couldn't load projects right now.</p>`;
    }
  }

  /* ================= EXPERIENCE / JOURNEY ================= */
  async function renderExperience() {
    const wrap = document.getElementById("timeline");
    try {
      const items = await PortfolioAPI.getExperience();
      if (!items.length) { wrap.innerHTML = `<p class="state-msg">No experience added yet.</p>`; return; }
      wrap.innerHTML = items
        .map((e) => {
          if (e.is_placeholder) {
            return `<div class="tl-item placeholder"><div class="tl-dot"></div><div class="tl-add">${esc(e.title)}</div></div>`;
          }
          const bullets = (e.highlights || []).map((h) => `<li>${esc(h)}</li>`).join("");
          return `
            <div class="tl-item">
              <div class="tl-dot"></div>
              <span class="tl-date">${esc(e.date_label)}</span>
              <h4 class="display">${esc(e.title)}</h4>
              <div class="tl-org">${esc(e.organization)}</div>
              <ul>${bullets}</ul>
            </div>`;
        })
        .join("");
    } catch (err) {
      wrap.innerHTML = `<p class="state-msg error">Couldn't load the timeline right now.</p>`;
    }
  }

  /* ================= CERTIFICATES ================= */
  async function renderCertificates() {
    const wrap = document.getElementById("cert-grid");
    try {
      const items = await PortfolioAPI.getCertificates();
      if (!items.length) {
        wrap.innerHTML = `<div class="cert-add"><div class="plus">+</div><span>No certificates added yet</span></div>`;
        return;
      }
      wrap.innerHTML = items
        .map((c) => {
          const pillars = (c.pillars || []).map((p) => `<span>${esc(p)}</span>`).join("");
          const thumb = c.image_url ? `<div class="cert-thumb"><img src="${esc(c.image_url)}" alt="${esc(c.title)} certificate" loading="lazy" decoding="async"></div>` : "";
          const meta = [
            c.cert_number ? ["Certificate No.", c.cert_number] : null,
            c.issue_date ? ["Date of Issue", c.issue_date] : null,
            c.security_code ? ["Security Code", c.security_code] : null,
            c.verify_url ? ["Verify at", c.verify_url.replace(/^https?:\/\//, "")] : null,
          ].filter(Boolean)
            .map(([label, val]) => `<div><span>${label}</span><b>${esc(val)}</b></div>`)
            .join("");
          return `
            <div class="cert-card">
              <div class="cert-top">
                ${thumb}
                <div class="cert-info">
                  <h4 class="display">${esc(c.title)}</h4>
                  <p>${esc(c.issuer)}</p>
                  <div class="cert-verified">✓ Verified</div>
                </div>
              </div>
              <div class="cert-body">
                <p>${esc(c.description || "")}</p>
                <div class="cert-pillars">${pillars}</div>
                <div class="cert-meta">${meta}</div>
              </div>
            </div>`;
        })
        .join("") + `<div class="cert-add"><div class="plus">+</div><span>Add your next certificate here</span></div>`;
    } catch (err) {
      wrap.innerHTML = `<p class="state-msg error">Couldn't load certificates right now.</p>`;
    }
  }

  /* ================= TYPED ROLE ================= */
  function startTypedRole() {
    const roles = ["Full-Stack Developer", "Bug Handler", "AI-Assisted Builder", "Problem Solver"];
    const typedEl = document.getElementById("typed");
    let ri = 0, ci = 0, deleting = false;
    (function loop() {
      const word = roles[ri];
      if (!deleting) {
        ci++; typedEl.textContent = word.slice(0, ci);
        if (ci === word.length) { deleting = true; setTimeout(loop, 1400); return; }
      } else {
        ci--; typedEl.textContent = word.slice(0, ci);
        if (ci === 0) { deleting = false; ri = (ri + 1) % roles.length; }
      }
      setTimeout(loop, deleting ? 45 : 85);
    })();
  }

  /* ================= CONTACT FORM ================= */
  const form = document.getElementById("contact-form");
  const formNote = document.getElementById("form-note");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitBtn = form.querySelector("button[type=submit]");
    const payload = {
      name: document.getElementById("f-name").value.trim(),
      email: document.getElementById("f-email").value.trim(),
      message: document.getElementById("f-msg").value.trim(),
      website: document.getElementById("f-website").value, // honeypot
    };
    submitBtn.setAttribute("disabled", "true");
    formNote.textContent = "Sending…";
    formNote.className = "form-note";
    try {
      const res = await PortfolioAPI.submitContact(payload);
      formNote.textContent = res.message || "Thanks — your message has been sent.";
      formNote.className = "form-note ok";
      form.reset();
    } catch (err) {
      formNote.textContent = err.message || "Something went wrong — please try emailing directly.";
      formNote.className = "form-note err";
    } finally {
      submitBtn.removeAttribute("disabled");
    }
  });

  /* ================= COMMAND PALETTE ================= */
  const cmdBackdrop = document.getElementById("cmdk-backdrop");
  const cmdInput = document.getElementById("cmdk-input");
  const cmdList = document.getElementById("cmdk-list");
  const commands = [
    { label: "Go to About", action: () => (location.hash = "about") },
    { label: "Go to Skills", action: () => (location.hash = "skills") },
    { label: "Go to Work", action: () => (location.hash = "work") },
    { label: "Go to Journey", action: () => (location.hash = "journey") },
    { label: "Go to Certificates", action: () => (location.hash = "certs") },
    { label: "Go to Contact", action: () => (location.hash = "contact") },
    { label: "Toggle theme", action: () => themeBtn.click() },
    { label: "Admin login", action: () => (window.location.href = "./admin/") },
  ];
  function renderCmd(filter = "") {
    cmdList.innerHTML = "";
    commands
      .filter((c) => c.label.toLowerCase().includes(filter.toLowerCase()))
      .forEach((c, i) => {
        const li = document.createElement("li");
        li.textContent = c.label;
        if (i === 0) li.classList.add("active");
        li.addEventListener("click", () => { c.action(); closeCmd(); });
        cmdList.appendChild(li);
      });
  }
  function openCmd() { cmdBackdrop.classList.add("show"); cmdInput.value = ""; renderCmd(); setTimeout(() => cmdInput.focus(), 50); }
  function closeCmd() { cmdBackdrop.classList.remove("show"); }
  cmdInput?.addEventListener("input", () => renderCmd(cmdInput.value));
  cmdBackdrop.addEventListener("click", (e) => { if (e.target === cmdBackdrop) closeCmd(); });
  window.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openCmd(); }
    if (e.key === "Escape") closeCmd();
  });

  /* ================= BOOT ================= */
  (async function boot() {
    startTypedRole();
    await Promise.all([renderProfile(), renderSkills(), initProjects(), renderExperience(), renderCertificates()]);
    initScrollFx();
  })();
});
