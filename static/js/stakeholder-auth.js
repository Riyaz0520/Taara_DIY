/* TAARAA Stakeholders Standalone Authentication & Registration */
(function (global) {
  const S = () => global.TaaraaStore;
  const UI = () => global.TaaraaUI;
  const esc = (v) => (S() ? S().escapeHtml(v) : String(v ?? ''));

  const STAKEHOLDER_ACCOUNTS = [
    { email: 'pri@gmail.com', password: 'pri@123', role: 'printer', label: 'Printer', target: '/portal/printer' },
    { email: 'inst@gmail.com', password: 'inst@123', role: 'installer', label: 'Installer', target: '/portal/installer' },
    { email: 'log@gmail.com', password: 'log@123', role: 'logistics', label: 'Logistic', target: '/portal/logistics' },
    { email: 'fab@gmail.com', password: 'fab@123', role: 'fabricator', label: 'Fabricator', target: '/portal/fabricator' },
  ];

  const ROLE_OPTIONS = [
    { key: 'printer', label: 'Printer', badge: 'PRINTER', nizamPrefix: 'NIZAM-PRN-CH-' },
    { key: 'fabricator', label: 'Fabricator', badge: 'FABRICATOR', nizamPrefix: 'NIZAM-FAB-CH-' },
    { key: 'logistics', label: 'Logistic', badge: 'LOGISTICS PARTNER', nizamPrefix: 'NIZAM-LOG-CH-' },
    { key: 'installer', label: 'Installer', badge: 'INSTALLER', nizamPrefix: 'NIZAM-INS-CH-' },
  ];

  function loadRegisteredStakeholders() {
    try {
      const raw = localStorage.getItem('taaraa_stakeholder_users');
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.filter((u) => u && u.role !== 'proof-runner') : [];
    } catch {
      return [];
    }
  }

  function saveRegisteredStakeholder(entry) {
    try {
      const em = String(entry?.email || '').trim().toLowerCase();
      if (!em || !entry?.password) return;
      const list = loadRegisteredStakeholders().filter((u) => String(u.email || '').trim().toLowerCase() !== em);
      list.push({ ...entry, email: em });
      localStorage.setItem('taaraa_stakeholder_users', JSON.stringify(list));
    } catch {}
  }

  function initSignIn() {
    const mount = document.getElementById('stakeholder-signin-mount');
    if (!mount) return;
    let showPass = false;
    let forgot = false;
    let authError = '';
    let userEmail = '';
    let userPass = '';

    const draw = () => {
      mount.innerHTML = `
        <div>
          <h1>Sign In</h1>
          <p>Enter your email and password to continue.</p>
          ${authError ? `<div style="background:#fef2f2;border:1px solid #fecaca;color:#b91c1c;padding:9px 12px;border-radius:8px;font-size:12.5px;margin-bottom:12px" data-si-error>${esc(authError)}</div>` : ''}
          <form data-signin-form>
            <label class="field"><span>Email Address</span><input type="email" required placeholder="you@company.com" value="${esc(userEmail)}" data-si-email /></label>
            <label class="field">
              <span>Password</span>
              <div class="password-box">
                <input type="${showPass ? 'text' : 'password'}" required placeholder="Enter password" value="${esc(userPass)}" data-si-pass />
                <button type="button" class="btn-ghost icon-button" data-toggle-pass aria-label="${showPass ? 'Hide password' : 'Show password'}">${global.icon(showPass ? 'eye-off' : 'eye', 17)}</button>
              </div>
            </label>
            <button class="btn-primary w-full mt-4" type="submit">Sign In ${global.icon('arrow-right', 15)}</button>
          </form>
          <div class="auth-footer">
            <button type="button" class="btn-link" data-forgot-btn>Forgot password?</button>
            <a href="/register">Register</a>
          </div>
          ${forgot ? '<div class="inline-notice">Need help signing in? Reset your password or register a new account.</div>' : ''}
        </div>
      `;
      global.refreshIcons(mount);

      const clearErr = () => {
        authError = '';
        mount.querySelector('[data-si-error]')?.remove();
      };
      mount.querySelector('[data-si-email]')?.addEventListener('input', (e) => {
        userEmail = e.target.value;
        clearErr();
      });
      mount.querySelector('[data-si-pass]')?.addEventListener('input', (e) => {
        userPass = e.target.value;
        clearErr();
      });
      mount.querySelector('[data-toggle-pass]')?.addEventListener('click', () => {
        showPass = !showPass;
        draw();
      });
      mount.querySelector('[data-forgot-btn]')?.addEventListener('click', () => {
        forgot = true;
        draw();
      });
      mount.querySelector('[data-signin-form]')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const em = (mount.querySelector('[data-si-email]')?.value || userEmail).trim().toLowerCase();
        const pw = mount.querySelector('[data-si-pass]')?.value ?? userPass;
        userEmail = em;
        userPass = pw;
        const submitBtn = mount.querySelector('[data-signin-form] button[type="submit"]');
        if (submitBtn) {
          submitBtn.disabled = true;
          submitBtn.textContent = 'Signing in...';
        }
        let match = null;
        let serverProfile = null;
        try {
          const res = await fetch('/api/auth/signin', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: em, password: pw }),
          });
          if (res.ok) {
            const data = await res.json();
            if (data?.success && data.user && data.user.role !== 'proof-runner') {
              match = data.user;
              serverProfile = data.profile || null;
            }
          }
        } catch {}
        if (!match) {
          const pool = [...STAKEHOLDER_ACCOUNTS, ...loadRegisteredStakeholders()];
          match = pool.find((acc) => String(acc.email || '').trim().toLowerCase() === em && acc.password === pw) || null;
        }
        if (!match) {
          authError = 'Invalid email or password. Please check your credentials and try again.';
          draw();
          return;
        }
        try {
          if (serverProfile && typeof serverProfile === 'object') {
            localStorage.setItem(`taaraa-stakeholder-${match.role}`, JSON.stringify(serverProfile));
          }
          localStorage.setItem(
            'taaraa_stakeholder_session',
            JSON.stringify({
              signedIn: true,
              email: match.email,
              role: match.role,
              label: match.label,
              target: match.target,
              signedInAt: new Date().toISOString(),
            })
          );
        } catch {}
        window.location.href = match.target || `/portal/${match.role || 'printer'}`;
      });
    };

    draw();
  }

  function initRegister() {
    const mount = document.getElementById('stakeholder-register-mount');
    if (!mount) return;

    mount.innerHTML = `
      <div>
        <h1>Create Account</h1>
        <p>Register your partner profile to continue.</p>
        <form data-sh-reg-form>
          <div class="form-grid">
            <label class="field">
              <span>Role<b> *</b></span>
              <select name="role" required>
                ${ROLE_OPTIONS.map((r) => `<option value="${esc(r.key)}">${esc(r.label)}</option>`).join('')}
              </select>
            </label>
            <label class="field"><span>Business Name<b> *</b></span><input name="businessName" type="text" required placeholder="Chennai Print Hub" /></label>
            <label class="field"><span>Mobile<b> *</b></span><input name="mobile" type="tel" required placeholder="+91 98765 43210" /></label>
            <label class="field"><span>Email<b> *</b></span><input name="email" type="email" required placeholder="you@company.com" /></label>
            <label class="field"><span>Address<b> *</b></span><input name="address" type="text" required placeholder="24 Mount Road, Chennai" /></label>
            <label class="field"><span>Pincode<b> *</b></span><input name="pincode" type="text" required placeholder="600002" /></label>
            <label class="field"><span>Password<b> *</b></span><input name="password" type="password" minlength="4" required placeholder="Create a password" /></label>
          </div>
          <div class="actions" style="justify-content:space-between;align-items:center">
            <a href="/signin" class="btn-link">Already registered? Sign In</a>
            <button type="submit" class="btn-primary">Register ${global.icon('arrow-right', 15)}</button>
          </div>
        </form>
      </div>
    `;
    global.refreshIcons(mount);

    mount.querySelector('[data-sh-reg-form]')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const v = Object.fromEntries(new FormData(e.target).entries());
      const roleMeta = ROLE_OPTIONS.find((r) => r.key === v.role) || ROLE_OPTIONS[0];
      const nizamId = `${roleMeta.nizamPrefix}${Math.floor(10000 + Math.random() * 89999)}`;
      const target = `/portal/${roleMeta.key}`;
      const emailClean = String(v.email || '').trim().toLowerCase();
      const submitBtn = mount.querySelector('[data-sh-reg-form] button[type="submit"]');
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Creating Account...';
      }

      saveRegisteredStakeholder({
        email: emailClean,
        password: v.password || '',
        role: roleMeta.key,
        label: roleMeta.label,
        target,
      });

      const profileObj = {
        businessName: String(v.businessName || '').trim(),
        role: roleMeta.key,
        roleLabel: roleMeta.label,
        roleBadge: roleMeta.badge,
        gst: '',
        mobile: String(v.mobile || '').trim(),
        email: emailClean,
        address: String(v.address || '').trim(),
        pincode: String(v.pincode || '').trim(),
        nizamId,
        avatar: '/assets/ravi_avatar.jpg',
        walletBalance: 45200,
      };

      try {
        localStorage.setItem(`taaraa-stakeholder-${roleMeta.key}`, JSON.stringify(profileObj));
        localStorage.setItem(
          'taaraa_stakeholder_session',
          JSON.stringify({
            signedIn: true,
            email: emailClean,
            role: roleMeta.key,
            label: roleMeta.label,
            target,
            signedInAt: new Date().toISOString(),
          })
        );
      } catch {}

      try {
        await fetch('/api/auth/register', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email: emailClean,
            password: v.password || '',
            role: roleMeta.key,
            label: roleMeta.label,
            profile: profileObj,
          }),
        });
      } catch {}

      if (S() && S().syncStakeholderToDb) {
        S().syncStakeholderToDb(roleMeta.key, { profile: profileObj });
      }

      window.location.href = target;
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    const switcher = document.querySelector('[data-mount-all-screens]');
    if (switcher && UI() && UI().mountAllScreensMenu) {
      UI().mountAllScreensMenu(switcher);
    }
    document.querySelector('[data-roles-signout]')?.addEventListener('click', async () => {
      try {
        const raw = localStorage.getItem('taaraa_stakeholder_session');
        const sess = raw ? JSON.parse(raw) : {};
        await fetch('/api/auth/signout', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: sess.email || '', role: sess.role || '' }),
        }).catch(() => {});
        localStorage.removeItem('taaraa_stakeholder_session');
      } catch {}
      window.location.href = '/signin';
    });
    initSignIn();
    initRegister();
  });
})(window);
