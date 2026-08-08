/* global PortfolioAPI */
document.addEventListener("DOMContentLoaded", () => {
  const loginView = document.getElementById("login-view");
  const dashView = document.getElementById("dashboard-view");
  const toastEl = document.getElementById("toast");

  function toast(msg, isErr = false) {
    toastEl.textContent = msg;
    toastEl.className = "toast show" + (isErr ? " err" : "");
    setTimeout(() => (toastEl.className = "toast"), 3000);
  }
  const esc = (s) => (s == null ? "" : String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])));

  /* ================= AUTH / VIEW SWITCH ================= */
  async function checkAuth() {
    if (!PortfolioAPI.isLoggedIn()) return showLogin();
    try {
      await PortfolioAPI.me();
      showDashboard();
    } catch (_) {
      PortfolioAPI.logout();
      showLogin();
    }
  }
  function showLogin() { loginView.style.display = "flex"; dashView.style.display = "none"; }
  function showDashboard() {
    loginView.style.display = "none"; dashView.style.display = "block";
    loadAllTabs();
  }

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;
    const errEl = document.getElementById("login-error");
    errEl.style.display = "none";
    try {
      const res = await PortfolioAPI.login(email, password);
      PortfolioAPI.setToken(res.token);
      showDashboard();
    } catch (err) {
      errEl.textContent = err.message || "Login failed.";
      errEl.style.display = "block";
    }
  });

  document.getElementById("logout-btn").addEventListener("click", () => {
    PortfolioAPI.logout();
    showLogin();
  });

  /* ================= TABS ================= */
  document.getElementById("admin-tabs").addEventListener("click", (e) => {
    const btn = e.target.closest(".tab-btn");
    if (!btn) return;
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    document.querySelectorAll(".tab-panel").forEach((p) => (p.style.display = "none"));
    document.getElementById(`tab-${btn.dataset.tab}`).style.display = "block";
  });

  function loadAllTabs() {
    loadProfile();
    loadProjects();
    loadSkills();
    loadExperience();
    loadCertificates();
    loadMessages();
  }

  /* ================= MODAL HELPER ================= */
  const modalBackdrop = document.getElementById("modal-backdrop");
  const modalTitle = document.getElementById("modal-title");
  const modalBody = document.getElementById("modal-body");
  function openModal(title, bodyHtml) {
    modalTitle.textContent = title;
    modalBody.innerHTML = bodyHtml;
    modalBackdrop.classList.add("show");
  }
  function closeModal() { modalBackdrop.classList.remove("show"); modalBody.innerHTML = ""; }
  document.getElementById("modal-close").addEventListener("click", closeModal);
  modalBackdrop.addEventListener("click", (e) => { if (e.target === modalBackdrop) closeModal(); });

  /* ================= PROFILE ================= */
  async function loadProfile() {
    const form = document.getElementById("profile-form");
    try {
      const p = await PortfolioAPI.getProfile();
      Object.entries(p).forEach(([key, val]) => {
        const field = form.elements[key];
        if (!field) return;
        if (field.type === "checkbox") field.checked = !!val;
        else field.value = val ?? "";
      });
      renderUploadPreview("avatar-preview", p.avatar_url, "image");
      renderUploadPreview("resume-preview", p.resume_url, "document");
    } catch (_) {
      /* no profile yet — form stays blank, first save will create it */
    }
  }

  function renderUploadPreview(containerId, url, kind) {
    const el = document.getElementById(containerId);
    if (!url) { el.innerHTML = ""; return; }
    el.innerHTML = kind === "image"
      ? `<img src="${esc(url)}" alt="preview">`
      : `<a href="${esc(url)}" target="_blank" rel="noopener">📄 View current file</a>`;
  }

  document.getElementById("avatar-upload").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const res = await PortfolioAPI.uploadFile(file, "image");
      document.querySelector("#profile-form [name=avatar_url]").value = res.url;
      renderUploadPreview("avatar-preview", res.url, "image");
      toast("Photo uploaded — click Save profile to apply.");
    } catch (err) { toast(err.message || "Upload failed", true); }
  });
  document.getElementById("resume-upload").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const res = await PortfolioAPI.uploadFile(file, "document");
      document.querySelector("#profile-form [name=resume_url]").value = res.url;
      renderUploadPreview("resume-preview", res.url, "document");
      toast("Resume uploaded — click Save profile to apply.");
    } catch (err) { toast(err.message || "Upload failed", true); }
  });

  document.getElementById("profile-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.target;
    const payload = {
      full_name: form.full_name.value.trim(),
      role_title: form.role_title.value.trim(),
      tagline: form.tagline.value.trim(),
      bio: form.bio.value.trim(),
      location: form.location.value.trim(),
      email: form.email.value.trim(),
      linkedin_url: form.linkedin_url.value.trim(),
      github_url: form.github_url.value.trim(),
      years_experience: Number(form.years_experience.value || 0),
      available_for_work: form.available_for_work.checked,
      avatar_url: form.avatar_url.value,
      resume_url: form.resume_url.value,
    };
    try {
      await PortfolioAPI.updateProfile(payload);
      toast("Profile saved.");
    } catch (err) {
      toast(err.message || "Could not save profile.", true);
    }
  });

  document.getElementById("password-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.target;
    const current = form.current_password.value;
    const next = form.new_password.value;
    const confirm = form.confirm_password.value;
    if (next !== confirm) { toast("New password and confirmation don't match.", true); return; }
    try {
      const res = await PortfolioAPI.changePassword(current, next);
      toast(res.message || "Password changed.");
      form.reset();
    } catch (err) {
      toast(err.message || "Could not change password.", true);
    }
  });

  /* ================= PROJECTS ================= */
  async function loadProjects() {
    const list = document.getElementById("projects-list");
    list.innerHTML = `<div class="skeleton" style="height:70px;"></div>`;
    try {
      const items = await PortfolioAPI.getProjects();
      if (!items.length) { list.innerHTML = `<div class="empty-state">No projects yet — add your first one.</div>`; return; }
      list.innerHTML = items.map((p) => `
        <div class="admin-row">
          <div class="admin-row-main"><h4>${esc(p.title)}${p.featured ? " ⭐" : ""}${!p.is_published ? ' <span class="badge">Draft</span>' : ""}</h4><p>${esc(p.category)} · /${esc(p.slug)}</p></div>
          <div class="admin-row-actions">
            <button class="icon-btn" data-edit="${p.id}" title="Edit">✎</button>
            <button class="icon-btn danger" data-delete="${p.id}" title="Delete">🗑</button>
          </div>
        </div>`).join("");
      list.querySelectorAll("[data-edit]").forEach((btn) => btn.addEventListener("click", () => editProject(items.find((p) => p.id == btn.dataset.edit))));
      list.querySelectorAll("[data-delete]").forEach((btn) => btn.addEventListener("click", () => deleteItem("project", btn.dataset.delete)));
    } catch (err) {
      list.innerHTML = `<div class="empty-state">Couldn't load projects.</div>`;
    }
  }

  function projectFormHtml(p = {}) {
    return `
      <form id="entity-form" class="admin-form" style="border:none; padding:0; max-width:none;">
        <div class="grid-2">
          <div class="form-group"><label>Title</label><input name="title" required value="${esc(p.title || "")}"></div>
          <div class="form-group"><label>Category</label><input name="category" value="${esc(p.category || "Web App")}"></div>
        </div>
        <div class="form-group"><label>Summary (one-line pitch)</label><input name="summary" required value="${esc(p.summary || "")}"></div>
        <div class="grid-2">
          <div class="form-group"><label>Live URL</label><input name="live_url" type="url" value="${esc(p.live_url || "")}"></div>
          <div class="form-group"><label>GitHub URL</label><input name="github_url" type="url" value="${esc(p.github_url || "")}"></div>
        </div>
        <div class="form-group"><label>Tech stack (comma separated)</label><input name="tech_stack" value="${esc((p.tech_stack || []).join(", "))}"></div>
        <div class="form-group"><label>Features (one per line)</label><textarea name="features" rows="3">${esc((p.features || []).join("\n"))}</textarea></div>
        <div class="form-group"><label>Problem</label><textarea name="problem" rows="2">${esc(p.problem || "")}</textarea></div>
        <div class="form-group"><label>Solution</label><textarea name="solution" rows="2">${esc(p.solution || "")}</textarea></div>
        <div class="form-group"><label>Architecture</label><textarea name="architecture" rows="2">${esc(p.architecture || "")}</textarea></div>
        <div class="form-group"><label>Challenges</label><textarea name="challenges" rows="2">${esc(p.challenges || "")}</textarea></div>
        <div class="form-group"><label>Results</label><textarea name="results" rows="2">${esc(p.results || "")}</textarea></div>
        <div class="form-group">
          <label>Project image</label>
          <input type="file" id="project-image-upload" accept="image/*">
          <input type="hidden" name="image_url" value="${esc(p.image_url || "")}">
          <div id="project-image-preview" class="upload-preview">${p.image_url ? `<img src="${esc(p.image_url)}">` : ""}</div>
        </div>
        <div class="checkbox-row form-group"><label><input type="checkbox" name="featured" ${p.featured ? "checked" : ""}> Featured</label></div>
        <div class="checkbox-row form-group"><label><input type="checkbox" name="is_published" ${p.is_published === false ? "" : "checked"}> Published (uncheck to save as a draft — hidden from the public site)</label></div>
        <button type="submit" class="btn btn-solid">${p.id ? "Save changes" : "Create project"}</button>
      </form>`;
  }

  function editProject(p) {
    openModal(p ? "Edit project" : "New project", projectFormHtml(p || {}));
    document.getElementById("project-image-upload").addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        const res = await PortfolioAPI.uploadFile(file, "image");
        document.querySelector("#entity-form [name=image_url]").value = res.url;
        document.getElementById("project-image-preview").innerHTML = `<img src="${esc(res.url)}">`;
      } catch (err) { toast(err.message || "Upload failed", true); }
    });
    document.getElementById("entity-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const f = e.target;
      const payload = {
        title: f.title.value.trim(),
        category: f.category.value.trim() || "Web App",
        summary: f.summary.value.trim(),
        live_url: f.live_url.value.trim(),
        github_url: f.github_url.value.trim(),
        tech_stack: f.tech_stack.value.split(",").map((s) => s.trim()).filter(Boolean),
        features: f.features.value.split("\n").map((s) => s.trim()).filter(Boolean),
        problem: f.problem.value.trim(),
        solution: f.solution.value.trim(),
        architecture: f.architecture.value.trim(),
        challenges: f.challenges.value.trim(),
        results: f.results.value.trim(),
        image_url: f.image_url.value,
        featured: f.featured.checked,
        is_published: f.is_published.checked,
      };
      try {
        if (p && p.id) await PortfolioAPI.updateProject(p.id, payload);
        else await PortfolioAPI.createProject(payload);
        toast("Project saved.");
        closeModal();
        loadProjects();
      } catch (err) {
        toast(err.message || "Could not save project.", true);
      }
    });
  }
  document.getElementById("new-project-btn").addEventListener("click", () => editProject(null));

  /* ================= SKILLS ================= */
  async function loadSkills() {
    const list = document.getElementById("skills-list");
    list.innerHTML = `<div class="skeleton" style="height:70px;"></div>`;
    try {
      const data = await PortfolioAPI.getSkills();
      const items = data.flat;
      if (!items.length) { list.innerHTML = `<div class="empty-state">No skills yet.</div>`; return; }
      list.innerHTML = items.map((s) => `
        <div class="admin-row">
          <div class="admin-row-main"><h4>${esc(s.name)}</h4><p>${esc(s.category)} · ${s.proficiency}%</p></div>
          <div class="admin-row-actions">
            <button class="icon-btn" data-edit="${s.id}" title="Edit">✎</button>
            <button class="icon-btn danger" data-delete="${s.id}" title="Delete">🗑</button>
          </div>
        </div>`).join("");
      list.querySelectorAll("[data-edit]").forEach((btn) => btn.addEventListener("click", () => editSkill(items.find((s) => s.id == btn.dataset.edit))));
      list.querySelectorAll("[data-delete]").forEach((btn) => btn.addEventListener("click", () => deleteItem("skill", btn.dataset.delete)));
    } catch (err) {
      list.innerHTML = `<div class="empty-state">Couldn't load skills.</div>`;
    }
  }

  function editSkill(s) {
    const p = s || {};
    openModal(s ? "Edit skill" : "New skill", `
      <form id="entity-form" class="admin-form" style="border:none; padding:0; max-width:none;">
        <div class="form-group"><label>Category</label><input name="category" required value="${esc(p.category || "")}" placeholder="e.g. Frontend"></div>
        <div class="form-group"><label>Skill name</label><input name="name" required value="${esc(p.name || "")}"></div>
        <div class="form-group"><label>Proficiency (0-100)</label><input name="proficiency" type="number" min="0" max="100" required value="${p.proficiency ?? 70}"></div>
        <button type="submit" class="btn btn-solid">${s ? "Save changes" : "Create skill"}</button>
      </form>`);
    document.getElementById("entity-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const f = e.target;
      const payload = { category: f.category.value.trim(), name: f.name.value.trim(), proficiency: Number(f.proficiency.value) };
      try {
        if (s && s.id) await PortfolioAPI.updateSkill(s.id, payload);
        else await PortfolioAPI.createSkill(payload);
        toast("Skill saved.");
        closeModal();
        loadSkills();
      } catch (err) { toast(err.message || "Could not save skill.", true); }
    });
  }
  document.getElementById("new-skill-btn").addEventListener("click", () => editSkill(null));

  /* ================= EXPERIENCE ================= */
  async function loadExperience() {
    const list = document.getElementById("experience-list");
    list.innerHTML = `<div class="skeleton" style="height:70px;"></div>`;
    try {
      const items = await PortfolioAPI.getExperience();
      if (!items.length) { list.innerHTML = `<div class="empty-state">No entries yet.</div>`; return; }
      list.innerHTML = items.map((it) => `
        <div class="admin-row">
          <div class="admin-row-main"><h4>${esc(it.title)}</h4><p>${esc(it.organization)} · ${esc(it.date_label)}</p></div>
          <div class="admin-row-actions">
            <button class="icon-btn" data-edit="${it.id}" title="Edit">✎</button>
            <button class="icon-btn danger" data-delete="${it.id}" title="Delete">🗑</button>
          </div>
        </div>`).join("");
      list.querySelectorAll("[data-edit]").forEach((btn) => btn.addEventListener("click", () => editExperience(items.find((i) => i.id == btn.dataset.edit))));
      list.querySelectorAll("[data-delete]").forEach((btn) => btn.addEventListener("click", () => deleteItem("experience", btn.dataset.delete)));
    } catch (err) {
      list.innerHTML = `<div class="empty-state">Couldn't load journey entries.</div>`;
    }
  }

  function editExperience(it) {
    const p = it || {};
    openModal(it ? "Edit entry" : "New entry", `
      <form id="entity-form" class="admin-form" style="border:none; padding:0; max-width:none;">
        <div class="form-group"><label>Title</label><input name="title" required value="${esc(p.title || "")}"></div>
        <div class="form-group"><label>Organization</label><input name="organization" required value="${esc(p.organization || "")}"></div>
        <div class="form-group"><label>Date label</label><input name="date_label" required value="${esc(p.date_label || "")}" placeholder="e.g. Jun - Jul 2026"></div>
        <div class="form-group"><label>Highlights (one per line)</label><textarea name="highlights" rows="3">${esc((p.highlights || []).join("\n"))}</textarea></div>
        <div class="checkbox-row form-group"><label><input type="checkbox" name="is_placeholder" ${p.is_placeholder ? "checked" : ""}> Show as an open "add a role" placeholder</label></div>
        <button type="submit" class="btn btn-solid">${it ? "Save changes" : "Create entry"}</button>
      </form>`);
    document.getElementById("entity-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const f = e.target;
      const payload = {
        title: f.title.value.trim(),
        organization: f.organization.value.trim(),
        date_label: f.date_label.value.trim(),
        highlights: f.highlights.value.split("\n").map((s) => s.trim()).filter(Boolean),
        is_placeholder: f.is_placeholder.checked,
      };
      try {
        if (it && it.id) await PortfolioAPI.updateExperience(it.id, payload);
        else await PortfolioAPI.createExperience(payload);
        toast("Entry saved.");
        closeModal();
        loadExperience();
      } catch (err) { toast(err.message || "Could not save entry.", true); }
    });
  }
  document.getElementById("new-experience-btn").addEventListener("click", () => editExperience(null));

  /* ================= CERTIFICATES ================= */
  async function loadCertificates() {
    const list = document.getElementById("certificates-list");
    list.innerHTML = `<div class="skeleton" style="height:70px;"></div>`;
    try {
      const items = await PortfolioAPI.getCertificates();
      if (!items.length) { list.innerHTML = `<div class="empty-state">No certificates yet.</div>`; return; }
      list.innerHTML = items.map((c) => `
        <div class="admin-row">
          <div class="admin-row-main"><h4>${esc(c.title)}</h4><p>${esc(c.issuer)}</p></div>
          <div class="admin-row-actions">
            <button class="icon-btn" data-edit="${c.id}" title="Edit">✎</button>
            <button class="icon-btn danger" data-delete="${c.id}" title="Delete">🗑</button>
          </div>
        </div>`).join("");
      list.querySelectorAll("[data-edit]").forEach((btn) => btn.addEventListener("click", () => editCertificate(items.find((c) => c.id == btn.dataset.edit))));
      list.querySelectorAll("[data-delete]").forEach((btn) => btn.addEventListener("click", () => deleteItem("certificate", btn.dataset.delete)));
    } catch (err) {
      list.innerHTML = `<div class="empty-state">Couldn't load certificates.</div>`;
    }
  }

  function editCertificate(c) {
    const p = c || {};
    openModal(c ? "Edit certificate" : "New certificate", `
      <form id="entity-form" class="admin-form" style="border:none; padding:0; max-width:none;">
        <div class="grid-2">
          <div class="form-group"><label>Title</label><input name="title" required value="${esc(p.title || "")}"></div>
          <div class="form-group"><label>Issuer</label><input name="issuer" required value="${esc(p.issuer || "")}"></div>
        </div>
        <div class="form-group"><label>Description</label><textarea name="description" rows="3">${esc(p.description || "")}</textarea></div>
        <div class="grid-2">
          <div class="form-group"><label>Certificate number</label><input name="cert_number" value="${esc(p.cert_number || "")}"></div>
          <div class="form-group"><label>Issue date</label><input name="issue_date" type="date" value="${esc(p.issue_date || "")}"></div>
        </div>
        <div class="grid-2">
          <div class="form-group"><label>Security code</label><input name="security_code" value="${esc(p.security_code || "")}"></div>
          <div class="form-group"><label>Verify URL</label><input name="verify_url" type="url" value="${esc(p.verify_url || "")}"></div>
        </div>
        <div class="form-group"><label>Pillars / tags (comma separated)</label><input name="pillars" value="${esc((p.pillars || []).join(", "))}"></div>
        <div class="form-group">
          <label>Certificate image</label>
          <input type="file" id="cert-image-upload" accept="image/*">
          <input type="hidden" name="image_url" value="${esc(p.image_url || "")}">
          <div id="cert-image-preview" class="upload-preview">${p.image_url ? `<img src="${esc(p.image_url)}">` : ""}</div>
        </div>
        <button type="submit" class="btn btn-solid">${c ? "Save changes" : "Create certificate"}</button>
      </form>`);
    document.getElementById("cert-image-upload").addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        const res = await PortfolioAPI.uploadFile(file, "image");
        document.querySelector("#entity-form [name=image_url]").value = res.url;
        document.getElementById("cert-image-preview").innerHTML = `<img src="${esc(res.url)}">`;
      } catch (err) { toast(err.message || "Upload failed", true); }
    });
    document.getElementById("entity-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const f = e.target;
      const payload = {
        title: f.title.value.trim(),
        issuer: f.issuer.value.trim(),
        description: f.description.value.trim(),
        cert_number: f.cert_number.value.trim(),
        issue_date: f.issue_date.value,
        security_code: f.security_code.value.trim(),
        verify_url: f.verify_url.value.trim(),
        pillars: f.pillars.value.split(",").map((s) => s.trim()).filter(Boolean),
        image_url: f.image_url.value,
      };
      try {
        if (c && c.id) await PortfolioAPI.updateCertificate(c.id, payload);
        else await PortfolioAPI.createCertificate(payload);
        toast("Certificate saved.");
        closeModal();
        loadCertificates();
      } catch (err) { toast(err.message || "Could not save certificate.", true); }
    });
  }
  document.getElementById("new-certificate-btn").addEventListener("click", () => editCertificate(null));

  /* ================= MESSAGES ================= */
  async function loadMessages() {
    const list = document.getElementById("messages-list");
    list.innerHTML = `<div class="skeleton" style="height:70px;"></div>`;
    try {
      const items = await PortfolioAPI.getMessages();
      const unread = items.filter((m) => !m.is_read).length;
      const badge = document.getElementById("msg-badge");
      if (unread > 0) { badge.style.display = "inline"; badge.textContent = unread; } else badge.style.display = "none";

      if (!items.length) { list.innerHTML = `<div class="empty-state">No messages yet.</div>`; return; }
      list.innerHTML = items.map((m) => `
        <div class="admin-row">
          <div class="admin-row-main">
            <h4>${!m.is_read ? '<span class="unread-dot"></span>' : ""}${esc(m.name)} — <span style="color:var(--text-faint); font-weight:400;">${esc(m.email)}</span></h4>
            <p style="font-family:'Inter',sans-serif; color:var(--text-dim); font-size:13px; margin-top:6px; white-space:pre-wrap;">${esc(m.message)}</p>
            <p style="margin-top:6px;">${esc(m.created_at)}</p>
          </div>
          <div class="admin-row-actions">
            ${!m.is_read ? `<button class="icon-btn" data-read="${m.id}" title="Mark read">✓</button>` : ""}
            <button class="icon-btn danger" data-delete="${m.id}" title="Delete">🗑</button>
          </div>
        </div>`).join("");
      list.querySelectorAll("[data-read]").forEach((btn) => btn.addEventListener("click", async () => {
        try { await PortfolioAPI.markMessageRead(btn.dataset.read); loadMessages(); } catch (err) { toast(err.message, true); }
      }));
      list.querySelectorAll("[data-delete]").forEach((btn) => btn.addEventListener("click", () => deleteItem("message", btn.dataset.delete)));
    } catch (err) {
      list.innerHTML = `<div class="empty-state">Couldn't load messages.</div>`;
    }
  }

  /* ================= GENERIC DELETE ================= */
  const deleters = {
    project: (id) => PortfolioAPI.deleteProject(id),
    skill: (id) => PortfolioAPI.deleteSkill(id),
    experience: (id) => PortfolioAPI.deleteExperience(id),
    certificate: (id) => PortfolioAPI.deleteCertificate(id),
    message: (id) => PortfolioAPI.deleteMessage(id),
  };
  const reloaders = {
    project: loadProjects, skill: loadSkills, experience: loadExperience,
    certificate: loadCertificates, message: loadMessages,
  };
  async function deleteItem(kind, id) {
    if (!confirm(`Delete this ${kind}? This can't be undone.`)) return;
    try {
      await deleters[kind](id);
      toast(`${kind[0].toUpperCase() + kind.slice(1)} deleted.`);
      reloaders[kind]();
    } catch (err) {
      toast(err.message || `Could not delete ${kind}.`, true);
    }
  }

  checkAuth();
});
