import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';
import { Wheel } from './Wheel';

type Level = 'public' | 'internal' | 'confidential' | 'secret';
type User = {id:number; login:string; clearance:Level};
type Resource = {id:number; title:string; classification:Level; allowed:boolean};
type DocumentData = {id:number; title:string; classification:Level; content:string};
const levels:Level[] = ['public','internal','confidential','secret'];
const names:Record<Level,string> = {public:'Общедоступный',internal:'Внутренний',confidential:'Конфиденциальный',secret:'Секретный'};
const BASE = import.meta.env.BASE_URL.replace(/\/+$/, '');
function getPage(): string {
  const rel = (BASE && location.pathname.startsWith(BASE) ? location.pathname.slice(BASE.length) : location.pathname).replace(/^\/+|\/+$/g, '');
  return rel === 'login' || rel === 'resources' || rel === 'wheel' ? rel : 'register';
}
class ApiError extends Error { constructor(public status:number, message:string){super(message);} }
async function api<T>(path:string, data?:unknown):Promise<T>{
  const response = await fetch(BASE+'/api'+path, {method:data===undefined?'GET':'POST',credentials:'same-origin',headers:data===undefined?{}:{'Content-Type':'application/json'},body:data===undefined?undefined:JSON.stringify(data)});
  const json = await response.json();
  if(!response.ok) throw new ApiError(response.status, typeof json.detail==='string'?json.detail:'Ошибка запроса');
  return json as T;
}
const message = (e:unknown) => e instanceof ApiError ? `HTTP ${e.status} — ${e.message}` : 'Не удалось связаться с сервером. Проверьте запуск контейнеров.';
function LevelTag({level}:{level:Level}){return <span className={'level '+level}>{level} · {levels.indexOf(level)}</span>}
function BrandMark(){return <div className="brand-mark" aria-hidden="true">MAC</div>}
function App(){
  const [page,setPage]=useState(getPage);
  const [user,setUser]=useState<User|null>(null);
  const [loading,setLoading]=useState(true);
  const [login,setLogin]=useState(''); const [password,setPassword]=useState('');
  const [notice,setNotice]=useState<{kind:'good'|'bad';text:string}|null>(null);
  const [busy,setBusy]=useState(false);
  const [resources,setResources]=useState<Resource[]>([]);
  const [result,setResult]=useState<{status:number; text:string; doc?:DocumentData}|null>(null);
  function go(next:string){history.pushState(null,'',`${BASE}/${next}`);setPage(next);setNotice(null);setResult(null);setPassword('');}
  useEffect(()=>{const back=()=>{setPage(getPage());setNotice(null);setResult(null);setPassword('');};window.addEventListener('popstate',back);return()=>window.removeEventListener('popstate',back);},[]);
  useEffect(()=>{api<User>('/me').then(setUser).catch((e:unknown)=>{if(!(e instanceof ApiError && e.status===401))setNotice({kind:'bad',text:message(e)});}).finally(()=>setLoading(false));},[]);
  async function refresh(){
    try{const u=await api<User>('/me');setUser(u);setResources(await api<Resource[]>('/resources'));}
    catch(e){setResources([]);setResult({status:e instanceof ApiError?e.status:0,text:message(e)});if(e instanceof ApiError&&e.status===401)setUser(null);}
  }
  useEffect(()=>{if(page==='resources'&&user){void refresh();}},[page,user?.id]);
  async function submit(e:FormEvent){e.preventDefault();setBusy(true);setNotice(null);
    try{
      if(page==='register'){const r=await api<{message:string;clearance:Level}>('/register',{login,password});setNotice({kind:'good',text:`HTTP 201 — ${r.message}. Уровень допуска: ${r.clearance}.`});setPassword('');}
      else{const u=await api<User>('/login',{login,password});setUser(u);go('resources');}
    }catch(e){setNotice({kind:'bad',text:message(e)});}finally{setBusy(false);}
  }
  async function open(id:number){setResult(null);setBusy(true);
    try{const doc=await api<DocumentData>('/resources/'+id);setResult({status:200,text:'Доступ разрешён сервером',doc});}
    catch(e){setResult({status:e instanceof ApiError?e.status:0,text:message(e)});if(e instanceof ApiError&&e.status===401){setUser(null);setResources([]);}}
    finally{setBusy(false);}
  }
  async function logout(){try{await api('/logout',{});setUser(null);setResources([]);setLogin('');go('login');}catch(e){setNotice({kind:'bad',text:message(e)});}}
  return (
    <>
      <div className="bg-grid-layer" aria-hidden="true" />
      <div className="ambient-stage" aria-hidden="true">
        <div className="ambient-rays" />
        <div className="ambient-orb" />
      </div>
      <header className="navbar">
        <div className="navbar-inner">
          <div className="brand">
            <BrandMark />
            <div>
              <strong>MAC / Хранилище</strong>
              <small>ЛАБОРАТОРНАЯ РАБОТА 04</small>
            </div>
          </div>
          <nav aria-label="Навигация">
            <button className={'nav-btn' + (page === 'register' ? ' active' : '')} onClick={() => go('register')}>Регистрация</button>
            <button className={'nav-btn' + (page === 'login' ? ' active' : '')} onClick={() => go('login')}>Вход</button>
            <button className={'nav-btn' + (page === 'resources' ? ' active' : '')} onClick={() => go('resources')}>Ресурсы</button>
            <button className={'nav-btn' + (page === 'wheel' ? ' active' : '')} onClick={() => go('wheel')}>Колесо</button>
            {user && <button className="nav-btn" onClick={logout}>Выйти</button>}
          </nav>
        </div>
      </header>
      <main>
        <div className="eyebrow">ИНФОРМАЦИОННАЯ БЕЗОПАСНОСТЬ / ВАРИАНТ 1</div>
        {page === 'wheel' ? <Wheel /> : page === 'resources' ? (
          <>
            <h1>Защищённые ресурсы</h1>
            <p className="intro">Мандатная модель доступа: сервер сравнивает допуск субъекта и секретность объекта.</p>
            {loading ? (
              <div className="panel">Проверка сессии…</div>
            ) : !user ? (
              <div className="panel">
                <h2>Требуется авторизация</h2>
                <p className="muted">Войдите, чтобы проверить доступ к документам.</p>
                <button className="btn btn-primary" onClick={() => go('login')}>Войти</button>
              </div>
            ) : (
              <>
                <section className="identity panel">
                  <div>
                    <div className="label">ТЕКУЩИЙ ПОЛЬЗОВАТЕЛЬ</div>
                    <h2>{user.login}</h2>
                    <span className="muted">Допуск: {names[user.clearance]}</span>
                  </div>
                  <LevelTag level={user.clearance} />
                  <button className="btn btn-ghost" onClick={() => {setResult(null); void refresh();}}>Обновить допуск</button>
                </section>
                <div className="resource-grid">
                  {resources.map(r => (
                    <article className="panel resource" key={r.id}>
                      <div className="resource-top">
                        <span className="label">ДОКУМЕНТ {String(r.id).padStart(2, '0')}</span>
                        <LevelTag level={r.classification} />
                      </div>
                      <h2>{r.title}</h2>
                      <p className={r.allowed ? 'allowed' : 'denied'}>{r.allowed ? '● Доступ разрешён' : '● Недостаточный допуск'}</p>
                      <button className="btn btn-ghost" disabled={busy} onClick={() => open(r.id)}>Проверить доступ →</button>
                    </article>
                  ))}
                </div>
                {result && (
                  <section aria-live="polite" className={'panel result ' + (result.status === 200 ? 'success' : 'failure')}>
                    <div className="label">ОТВЕТ BACKEND</div>
                    <h2>{result.status === 200 ? 'HTTP 200 — OK' : result.status === 403 ? 'HTTP 403 — Forbidden' : `HTTP ${result.status || '—'}`}</h2>
                    <p>{result.text}</p>
                    {result.status === 403 && (
                      <div className="meme">
                        <img src={`${BASE}/denied.jpg`} alt="Доступ запрещён" />
                      </div>
                    )}
                    {result.doc && (
                      <>
                        <h3>{result.doc.title}</h3>
                        <p className="document">{result.doc.content}</p>
                      </>
                    )}
                  </section>
                )}
              </>
            )}
            {notice && <p role="alert" className={'notice ' + notice.kind}>{notice.text}</p>}
          </>
        ) : (
          <>
            <h1>{page === 'register' ? 'Регистрация пользователя' : 'Вход в систему'}</h1>
            <p className="intro">{page === 'register' ? 'Создайте учебную учётную запись с начальным уровнем public.' : 'Авторизуйтесь для демонстрации проверки уровня допуска.'}</p>
            <div className="auth-grid">
              <section className="panel">
                <h2>{page === 'register' ? 'Новая учётная запись' : 'Данные учётной записи'}</h2>
                <form onSubmit={submit}>
                  <label htmlFor="login">Логин</label>
                  <div className="field-box">
                    <input id="login" value={login} onChange={e => setLogin(e.target.value)} placeholder="student_01" autoComplete="username" required />
                  </div>
                  <label htmlFor="password">Пароль</label>
                  <div className="field-box">
                    <input id="password" type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Введите пароль" autoComplete={page === 'register' ? 'new-password' : 'current-password'} required />
                  </div>
                  {page === 'register' && <small className="muted">От 8 символов: заглавная и строчная буквы, цифра и спецсимвол.</small>}
                  <button className="btn btn-primary" disabled={busy} type="submit">{busy ? 'Отправка…' : page === 'register' ? 'Зарегистрироваться' : 'Войти'}</button>
                </form>
                {page === 'register' && notice?.kind === 'good' && (
                  <div className="meme">
                    <img src={`${BASE}/success.jpg`} alt="Успешная регистрация" />
                    <p>Поздравляем, ты теперь субъект доступа!</p>
                  </div>
                )}
                {notice && <p role="alert" className={'notice ' + notice.kind}>{notice.text}</p>}
                <button className="text-button" onClick={() => go(page === 'register' ? 'login' : 'register')}>{page === 'register' ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Зарегистрироваться'}</button>
              </section>
              <aside className="panel explanation">
                <div className="label">ПОЛИТИКА ДОСТУПА</div>
                <h2>Четыре уровня секретности</h2>
                {[...levels].reverse().map(l => (
                  <div className="level-row" key={l}>
                    <LevelTag level={l} />
                    <span>{names[l]}</span>
                  </div>
                ))}
                <p className="muted">Новый пользователь получает public. Повышение допуска выполняет только доверенный администратор. Пароли хэшируются на сервере алгоритмом Argon2id.</p>
              </aside>
            </div>
          </>
        )}
      </main>
      <footer>
        <span>MAC · React / FastAPI / PostgreSQL · Данные документов вымышлены</span>
        <a href="/">← k0p0tb.space</a>
      </footer>
    </>
  );
}
createRoot(document.getElementById('root')!).render(<App/>);
