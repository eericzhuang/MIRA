'use strict';
/* MIRA login gate. Credentials must be provisioned by the deployment owner. */
(function () {
  const AUTH_API = (location.protocol === 'http:' || location.protocol === 'https:')
    ? '' : 'http://127.0.0.1:8000';
  const TKEY = 'mira_auth_token';
  const UKEY = 'mira_auth_user';
  let _token = null;
  let _user = null;

  try {
    _token = localStorage.getItem(TKEY);
    _user = JSON.parse(localStorage.getItem(UKEY) || 'null');
  } catch (_) {}

  function save(token, user) {
    _token = token;
    _user = user;
    try {
      localStorage.setItem(TKEY, token);
      localStorage.setItem(UKEY, JSON.stringify(user));
    } catch (_) {}
  }

  async function api(path, body) {
    const response = await fetch(AUTH_API + path, {
      method: body ? 'POST' : 'GET',
      headers: Object.assign(
        { 'Content-Type': 'application/json' },
        _token ? { Authorization: 'Bearer ' + _token } : {}
      ),
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!response.ok) {
      const error = new Error((await response.text().catch(() => '')) || ('HTTP ' + response.status));
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  function showLogin() {
    return new Promise((resolve) => {
      const appShell = document.querySelector('.app');
      if (appShell) appShell.style.display = 'none';
      document.body.classList.add('auth-gate');

      const screen = document.createElement('div');
      screen.className = 'login-screen';
      screen.innerHTML = `
        <div class="login-card">
          <div class="login-brand">
            <div class="login-logo">M</div>
            <div>
              <div class="login-title">MIRA 医疗智能诊断平台</div>
              <div class="login-sub">Medical Intelligent Reasoning Assistant</div>
            </div>
          </div>
          <form class="login-form" autocomplete="off">
            <label class="login-field">
              <span>用户名</span>
              <input name="username" type="text" placeholder="请输入用户名" required />
            </label>
            <label class="login-field">
              <span>密码</span>
              <input name="password" type="password" placeholder="请输入密码" required />
            </label>
            <div class="login-error" role="alert"></div>
            <button type="submit" class="login-btn">登录</button>
          </form>
          <div class="login-demo-note">账号由项目管理员预先配置，请使用分配给你的凭证。</div>
          <div class="login-foot">研究演示用途，非临床使用。所有 AI 结论均需医生审核。</div>
        </div>`;

      document.body.appendChild(screen);
      const form = screen.querySelector('form');
      const errorBox = screen.querySelector('.login-error');
      const submit = form.querySelector('.login-btn');

      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorBox.textContent = '';
        submit.disabled = true;
        submit.textContent = '登录中…';
        try {
          const result = await api('/api/auth/login', {
            username: form.username.value.trim(),
            password: form.password.value,
          });
          save(result.token, result.user);
          screen.remove();
          document.body.classList.remove('auth-gate');
          if (appShell) appShell.style.display = '';
          resolve(result.user);
        } catch (error) {
          errorBox.textContent = error.status === 401 ? '用户名或密码错误'
            : error.status === 503 ? '服务器数据库未配置，登录不可用'
              : '登录失败，请确认后端服务已启动';
          submit.disabled = false;
          submit.textContent = '登录';
        }
      });
      form.username.focus();
    });
  }

  window.MiraAuth = {
    token: () => _token,
    user: () => _user,
    clear() {
      _token = null;
      _user = null;
      try {
        localStorage.removeItem(TKEY);
        localStorage.removeItem(UKEY);
      } catch (_) {}
    },
    logout() { this.clear(); location.reload(); },
    onUnauthorized() { this.clear(); location.reload(); },
    async ensureAuth() {
      if (_token) {
        try {
          const current = await api('/api/auth/me');
          save(_token, current.user);
          return current.user;
        } catch (_) {
          this.clear();
        }
      }
      return showLogin();
    },
  };
})();
