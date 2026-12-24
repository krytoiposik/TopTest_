const main = document.querySelector('main')
const nav = document.querySelector('nav')
let user = JSON.parse(sessionStorage.getItem('user') || 'null')
let registeredName = ''
let nextPage = 'blog'
let version = 0
const esc = value => String(value ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const back = '<a class="back" href="/blog">← К блогу</a>'
let pendingKey=null
let forgetKey=()=>{}
function go(page){
  const paths={login:'/login',blog:'/blog',register:'/registration'}
  const path=page.startsWith('post/')?'/posts/'+page.slice(5):paths[page]||'/ui/#'+page
  if(page==='welcome')history.replaceState(null,'',path)
  else history.pushState(null,'',path)
  render()
}
const registrationNoticeTime=15000
function showKey(container,{onReveal=()=>{},onHide=()=>{},onExpire=()=>{}}={}){
  if(!pendingKey)return ()=>{}
  let credentials=pendingKey
  pendingKey=null
  const key=document.createElement('button')
  key.className='key'
  key.type='button'
  key.setAttribute('aria-expanded','false')
  key.setAttribute('aria-controls','registrationCredentials')
  key.textContent='🔑 Показать данные для входа'
  const details=document.createElement('div')
  details.className='credentials'
  details.id='registrationCredentials'
  details.hidden=true
  let timer
  function hide(){
    clearTimeout(timer)
    details.textContent=''
    details.hidden=true
    key.setAttribute('aria-expanded','false')
    key.textContent='🔑 Показать данные для входа'
  }
  key.onclick=()=>{
    if(!details.hidden){hide();onHide();return}
    details.textContent='Логин: '+credentials.name+'\nПароль: '+credentials.password
    details.hidden=false
    key.setAttribute('aria-expanded','true')
    key.textContent='🔑 Скрыть данные'
    onReveal()
    timer=setTimeout(()=>{hide();onExpire()},registrationNoticeTime)
  }
  container.append(key,details)
  return ()=>{
    hide()
    credentials=null
    key.remove()
    details.remove()
  }
}
function showSuccessNotice(username){
  const notice=document.createElement('div')
  notice.className='successNotice'
  notice.tabIndex=-1
  notice.innerHTML='<span aria-hidden="true">✓</span><div class="noticeBody">'+
    '<div role="status" aria-live="polite" aria-atomic="true"></div>'+
    '<div class="noticeActions"></div></div>'+
    '<button type="button" class="noticeClose" aria-label="Закрыть уведомление" title="Закрыть уведомление">×</button>'
  document.body.append(notice)
  notice.querySelector('[role=status]').innerHTML='<h2>Аккаунт успешно создан!</h2><p>Вы вошли как <strong>@'+esc(username)+'</strong>.</p>'
  const deadline=Date.now()+registrationNoticeTime
  let timer
  let clearCredentials=()=>{}
  function removeNotice(restoreFocus=false){
    clearTimeout(timer)
    const focused=notice.contains(document.activeElement)
    clearCredentials()
    notice.remove()
    if(forgetKey===removeNotice)forgetKey=()=>{}
    if(restoreFocus&&focused)main.querySelector('.blogStart h1')?.focus({preventScroll:true})
  }
  const dismiss=()=>removeNotice(true)
  function schedule(){
    clearTimeout(timer)
    const remaining=deadline-Date.now()
    if(remaining<=0)dismiss()
    else timer=setTimeout(dismiss,remaining)
  }
  clearCredentials=showKey(notice.querySelector('.noticeActions'),{
    onReveal:()=>clearTimeout(timer),
    onHide:schedule,
    onExpire:dismiss
  })
  notice.querySelector('.noticeClose').onclick=dismiss
  notice.onkeydown=event=>{if(event.key==='Escape'){event.preventDefault();dismiss()}}
  forgetKey=removeNotice
  schedule()
  notice.focus({preventScroll:true})
}
window.addEventListener('pagehide',()=>{forgetKey();pendingKey=null})
function session(data) {
  user = data
  if (data) sessionStorage.setItem('user',JSON.stringify(data))
  else sessionStorage.removeItem('user')
}
async function api(path,method='GET',body) {
  const headers = {}
  if (user) headers['X-Auth-Token'] = user.token
  if (typeof body === 'string') headers['Content-Type'] = 'application/json'
  const response = await fetch('/api/'+path,{method,headers,body})
  const data = await response.json().catch(()=>null)
  if (!response.ok) throw {status:response.status,data}
  return data
}
function problem(e) {
  return ({401:'Войдите снова, чтобы продолжить.',403:'Только автор может изменить публикацию.',404:'Такого поста не существует'})[e.status] ||
    (typeof e.data?.message==='string' && e.data.message) || 'Не удалось выполнить запрос. Проверьте соединение и повторите попытку.'
}
const brand='<a class="brand" href="/registration"><i></i>toptest</a>'
function field(name,title,type,placeholder,attrs='',value='',max=0){
  const options=' required name="'+name+'" placeholder="'+placeholder+'" '+attrs+(max?' maxlength="'+max+'"':'')
  const control=type==='textarea'?'<textarea '+options+'>'+esc(value)+'</textarea>':
    '<input type="'+type+'" '+options+(type==='password'?' id="password"':'')+' value="'+esc(value)+'">'
  const label='<label><span>'+title+(max?'<output></output>':'')+'</span>'+control+'<b role="alert"></b></label>'
  if(type!=='password')return label
  return '<div class="passwordField">'+label+
    '<button type="button" class="passwordToggle" aria-controls="password" aria-label="Показать пароль" title="Показать пароль">'+
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M2 12s3.7-7 10-7 10 7 10 7-3.7 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/><path class="eyeSlash" d="M3 3l18 18"/></svg></button></div>'
}
function photo(avatar){
  return '<label class="upload '+(avatar?'avatar':'')+'"><span>'+(avatar?'Добавить аватар':'Фотография')+'<em>Необязательно</em></span>'+
    '<input name="image" type="file" accept="image/*"><strong>Выбрать фото или скриншот<small>Можно вставить через Ctrl+V. JPG, JPEG, PNG до 2 МБ.</small></strong><b role="alert"></b></label><button type="button" class="resetPhoto" hidden>Убрать выбранный файл</button>'
}
async function preparePicture(file){
  if(!file?.size)throw Error('Файл пуст. Выберите другой снимок.')
  if(file.size>2097152)throw Error('Максимальный размер 2 МБ')
  const png=/[.]png$/i.test(file.name)
  const jpeg=/[.]jpe?g$/i.test(file.name)
  if(!(png && file.type==='image/png'||jpeg && file.type==='image/jpeg'))throw Error('Только jpg, jpeg, png')
  const bytes=new Uint8Array(await file.slice(0,8).arrayBuffer())
  if(png?bytes.join()!=='137,80,78,71,13,10,26,10':bytes[0]!==255||bytes[1]!==216)throw Error('Только jpg, jpeg, png')
  const img=new Image()
  const src=URL.createObjectURL(file)
  try{
    img.src=src
    await img.decode()
    if(img.naturalWidth*img.naturalHeight>24000000)throw Error('Изображение больше 24 мегапикселей')
    return file
  }finally{URL.revokeObjectURL(src)}
}
function attachPicture(f){
  const input=f.elements.image
  const area=input.closest('label'), box=area.querySelector('strong'), original=box.innerHTML
  const reset=f.querySelector('.resetPhoto'), msg=area.querySelector('b')
  let ticket=0
  function clear(){
    ticket++
    f.picture=null
    f.pictureError=''
    input.value=''
    msg.textContent=''
    box.innerHTML=original
    reset.hidden=true
  }
  async function choose(files){
    const filesCopy=Array.from(files)
    if(!filesCopy.length)return
    clear()
    const current=ticket
    reset.hidden=false
    f.pictureError='Дождитесь обработки снимка.'
    box.textContent='Обрабатываем снимок…'
    if(f.elements.removeImage)f.elements.removeImage.checked=false
    try{
      if(filesCopy.length>1)throw Error('Выберите только один снимок.')
      const result=await preparePicture(filesCopy[0])
      const url=await new Promise((ok,fail)=>{
        const reader=new FileReader()
        reader.onload=()=>ok(reader.result)
        reader.onerror=()=>fail(Error('Не удалось прочитать снимок.'))
        reader.readAsDataURL(result)
      })
      if(current!==ticket)return
      f.picture=result
      f.pictureError=''
      msg.textContent=''
      box.innerHTML='<img class="thumb" alt="Предпросмотр" src="'+esc(url)+'">'+esc(result.name)+' · '+Math.ceil(result.size/1024)+' КБ'
    }catch(e){
      if(current!==ticket)return
      box.innerHTML=original
      f.pictureError=msg.textContent=e.name==='Error'?e.message:'Не удалось обработать файл. Выберите другой снимок.'
      msg.scrollIntoView({block:'nearest'})
    }
  }
  reset.onclick=clear
  input.onchange=()=>choose(input.files)
  if(f.elements.removeImage)f.elements.removeImage.onchange=()=>{if(f.elements.removeImage.checked)clear()}
  area.ondragover=e=>{e.preventDefault();area.classList.add('over')}
  area.ondragleave=()=>area.classList.remove('over')
  area.ondrop=e=>{e.preventDefault();area.ondragleave();choose(e.dataTransfer.files)}
  f.choosePicture=choose
}
document.addEventListener('paste',event=>{
  const files=event.clipboardData?.files
  const f=main.querySelector('form')
  if(files?.length && f?.choosePicture){event.preventDefault();f.choosePicture(files)}
})
function form(title,body,submit,footer='',intro=''){
  main.innerHTML=intro+'<form novalidate><h1>'+title+'</h1>'+body+'<button aria-live="polite">'+submit+'</button><b role="alert"></b>'+footer+'</form>'
  const f=main.querySelector('form')
  for(const out of f.querySelectorAll('output')){
    const input=out.parentElement.nextElementSibling
    const warning=input.parentElement.querySelector('b')
    input.onpaste=e=>{
      const text=e.clipboardData?.getData('text/plain')
      if(!text)return
      const available=input.maxLength-input.value.length+input.selectionEnd-input.selectionStart
      if(text.length<=available)return
      e.preventDefault()
      input.setRangeText(text.slice(0,available),input.selectionStart,input.selectionEnd,'end')
      input.oninput()
      warning.textContent=input.maxLength+' символов максимум'
    }
    input.onbeforeinput=e=>{
      if(!e.inputType.startsWith('insert'))return
      const length=input.value.length-(input.selectionEnd-input.selectionStart)+(e.data?.length||1)
      if(length>input.maxLength)warning.textContent=input.maxLength+' символов максимум'
    }
    input.oninput=()=>{
      out.textContent=input.value.length+' / '+input.maxLength
      if(input.value.length<input.maxLength)warning.textContent=''
    }
    input.oninput()
  }
  if(f.elements.image)attachPicture(f)
  return f
}
function bind(f,send,login=false) {
  f.onsubmit=async event=>{
    event.preventDefault()
    const button=f.querySelector('button:not([type=button])')
    if(button.disabled)return
    f.querySelectorAll('b').forEach(b=>b.textContent='')
    if(f.pictureError)f.elements.image.closest('label').querySelector('b').textContent=f.pictureError
    let first=null
    const error=(name,msg)=>{
      const input=f.elements.namedItem(name)
      const box=input?.parentElement.querySelector('b') || f.querySelector('form > b')
      box.textContent=msg
      if(!input)box.scrollIntoView({block:'center'})
      if(!first)first=input
    }
    const data=new FormData(f)
    const lengthError='Значение не должно быть менее 3 и более 20 символов'
    const loginError='Неправильный логин. Может состоять только из латинских букв и цифр, без спецсимволов'
    for(const input of f.querySelectorAll('[required]')){
      const {name,value}=input
      if(!value.trim())error(name,login?'Поле не может быть пустым':'Это значение не должно быть пустым')
      else if(name==='username'&&!/^[a-zA-Z0-9]+$/.test(value))error(name,loginError)
      else if(['firstName','lastName','username'].includes(name)&&(value.trim().length<3||value.trim().length>20))
        error(name,login?'Неправильный логин. Может быть не менее 3 и не более 20 символов':lengthError)
      else if(name==='phone'&&!/^[+][0-9]{11}$/.test(value))error(name,'Укажите верный номер телефона')
      else if(name==='birthDay'&&!input.validity.valid)error(name,'Укажите верную дату рождения')
      else if(!login&&name==='password'&&!/^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[^a-zA-Z0-9])[!-~]{8,12}$/.test(value))
        error(name,'Пароль от 8 до 12 символов, обязательно буква латиницы, цифра, спецсимвол, буквы в разном регистре')
    }
    if(f.elements.namedItem('title')&&first)error('general','Невозможно создать пустой пост')
    if(f.pictureError)error('image',f.pictureError)
    if(first){
      first.focus({preventScroll:true})
      first.closest('label').scrollIntoView({block:'center'})
      return
    }
    data.delete('image')
    if(f.picture)data.set('image',f.picture)
    const label=button.textContent
    const progress=text=>{button.textContent=text}
    button.disabled=true
    progress(f.elements.firstName?'Создаём аккаунт…':login?'Входим в аккаунт…':'Сохраняем публикацию…')
    try {await send(data,progress)}
    catch(e){
      if(login && e.status===401) error('password','Проверьте логин и пароль')
      else if(login)error('general','Ошибка. Попробуйте еще раз позже')
      else if(Array.isArray(e.data?.message)){
        for(const item of e.data.message)error(item.path,item.code==='2'?item.message.replace(/^п/,'П'):item.message)
      } else if(e.status===401||e.status===403&&e.data?.error==='Необходимо авторизоваться') {
        session(null)
        nextPage=location.hash.slice(1)||'blog'
        go('login')
      } else error('general',problem(e))
    } finally {
      button.disabled=false
      button.textContent=label
      if(first){
        first.focus({preventScroll:true})
        first.closest('label').scrollIntoView({block:'center'})
      }
    }
  }
}
function auth(register,username='',notice='') {
  const names='minlength="3"'
  const date = years=>{
    const d=new Date()
    d.setFullYear(d.getFullYear()-years)
    if(years===101)d.setDate(d.getDate()+1)
    return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')
  }
  document.body.className=register?'access register':'access'
  const intro='<aside>'+brand+'<h2>Создавайте публикации, находите интересное и общайтесь.</h2><div class="by"><i>М</i><div>Мария Иванова<small>Уже делится моментами</small></div></div></aside>'
  if(location.hash==='#created' && registeredName){
    main.innerHTML=intro+'<section><h1>Аккаунт создан</h1><p>Автоматический вход не удался. Войдите с логином <strong>'+esc(registeredName)+'</strong> и паролем, который вы указали при регистрации.</p><a class="btn" href="/login">Войти</a></section>'
    return
  }
  let body='<p>'+(register?'Присоединяйтесь к сообществу TopTest':notice||'Войдите, чтобы продолжить')+'</p>'
  if(register)body+='<div class="pair">'+field('firstName','Имя','text','Ваше имя',names)+field('lastName','Фамилия','text','Фамилия',names)+'</div>'
  body+=field('username','Логин','text',register?'От 3 до 20 символов':'Введите логин','autocomplete="username" pattern="[a-zA-Z0-9]{3,20}"',username)
  if(register)body+='<div class="pair contact">'+field('phone','Номер телефона','tel','+7 (012) 345-67-89','pattern="[+][0-9]{11}"')+field('birthDay','Дата рождения','date','','min="'+date(101)+'" max="'+date(18)+'"')+'</div>'
  body+=field('password','Пароль','password',register?'От 8 до 12 символов':'Введите пароль',register?'autocomplete="new-password" pattern="(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[^a-zA-Z0-9]).{8,12}"':'autocomplete="current-password"')
  if(register)body+='<small>Латиница, оба регистра, цифра и спецсимвол</small>'+photo(true)
  const f=form(register?'Создать аккаунт':'С возвращением!',body,register?'Создать аккаунт':'Войти',
    '<footer>'+(register?'Уже есть аккаунт? <a href="/login">Войти</a>':'Нет аккаунта? <a href="/registration">Зарегистрироваться</a>')+'</footer>',intro)
  if(register)f.elements.phone.oninput=e=>{e.target.value=e.target.value.replace(/[ ()-]/g,'')}
  const password=f.elements.password
  const toggle=f.querySelector('.passwordToggle')
  toggle.onclick=()=>{
    const show=password.type==='password'
    password.type=show?'text':'password'
    const action=show?'Скрыть пароль':'Показать пароль'
    toggle.setAttribute('aria-label',action)
    toggle.title=action
    toggle.classList.toggle('revealed',show)
  }
  bind(f,async (data,progress)=>{
    if(register){
      await api('registration','POST',data)
      progress('Аккаунт создан. Входим…')
      registeredName=data.get('username')
      pendingKey={name:registeredName,password:data.get('password')}
      nextPage='blog'
      try{
        session(await api('login','POST',JSON.stringify({username:registeredName,password:data.get('password')})))
        registeredName=''
        go('welcome')
      }catch{
        go('created')
      }
    }else{
      session(await api('login','POST',JSON.stringify(Object.fromEntries(data))))
      registeredName=''
      go(nextPage)
      nextPage='blog'
    }
  },!register)
}
function editor(post){
  const f=form(post?'Редактирование':'<span class="desktop">Создать публикацию</span><span class="mobile">Новая публикация</span>',
    field('title','Заголовок','text','Название публикации','',post?.title,40)+
    field('description','Описание','textarea','Коротко о главном','',post?.description,100)+
    field('content','Текст публикации','textarea','Расскажите свою историю...','',post?.content,1000)+
    photo(false)+(post?.mainImage?'<label><input type="checkbox" name="removeImage" value="true"> Удалить фото</label>':''),
    post?'Сохранить':'Опубликовать')
  bind(f,async data=>{
    if(data.has('removeImage'))data.delete('image')
    const result=post?await api('posts/'+post.id,'PATCH',data):await api('createPost','POST',data)
    go('post/'+(post?.id??result.item.id))
  })
}
function card(p,full=false){
  const own=user?.id===p.authorId
  const author=p.authorName||(own?user.username:'Автор №'+Number(p.authorId))
  const date=new Date(p.createdAt).toLocaleDateString('ru',{day:'numeric',month:'long',year:'numeric'})
  const by='<div class="by"><i>'+esc(author[0].toUpperCase())+'</i><div>'+esc(author)+'<small>'+date+'</small></div></div>'
  const empty='<div class="cover">Без фотографии</div>'
  const src=p.mainImage?.cdnUrl
  const picture=src?'<img class="cover" alt="Фото публикации" src="'+esc(new URL(src,location.href).pathname)+'">':empty
  const title='<h2>'+esc(p.title)+'</h2>'
  if(!full)return '<a class="post" href="/posts/'+Number(p.id)+'">'+by+picture+title+'<p>'+esc(p.description)+'</p></a>'
  return '<h1 class="desktop">Публикация</h1><a class="mobile" href="/blog">← Назад</a><article>'+by+picture+
    '<div class="story">'+title+'<p>'+esc(p.content)+'</p></div><div class="actions">'+
    (own?'<div class="row"><a href="#edit/'+Number(p.id)+'">Изменить</a><button class="danger">Удалить</button></div>':'')+
    '<a class="btn" href="/blog">Смотреть другие публикации</a></div></article>'
}
function viewImage(source){
  const dialog=document.createElement('dialog')
  dialog.id='viewer'
  dialog.setAttribute('aria-label','Просмотр изображения')
  dialog.innerHTML='<div class="tools"><button aria-label="Уменьшить">−</button><output></output><button aria-label="Увеличить">+</button><button>1:1</button><button>Целиком</button><button autofocus>Закрыть</button></div><div class="stage" tabindex="0"><img alt="Изображение публикации"></div>'
  document.body.append(dialog)
  const stage=dialog.querySelector('.stage'), image=stage.querySelector('img')
  const [minus,plus,actual,fit,close]=dialog.querySelectorAll('button')
  let scale=1, fitted=true
  function resize(value,x=stage.clientWidth/2,y=stage.clientHeight/2){
    const w=source.naturalWidth,h=source.naturalHeight
    const base=Math.min(1,stage.clientWidth/w,stage.clientHeight/h)
    const fx=(stage.scrollLeft+x-Math.max(0,(stage.clientWidth-w*scale)/2))/(w*scale)
    const fy=(stage.scrollTop+y-Math.max(0,(stage.clientHeight-h*scale)/2))/(h*scale)
    scale=Math.min(5,Math.max(base,value||base))
    fitted=scale===base
    image.style.width=w*scale+'px'
    dialog.querySelector('output').textContent=Math.round(scale*100)+'%'
    stage.scrollLeft=fitted?0:fx*w*scale-x
    stage.scrollTop=fitted?0:fy*h*scale-y
    image.style.cursor=fitted?'zoom-in':'zoom-out'
  }
  minus.onclick=()=>resize(scale/1.4)
  plus.onclick=()=>resize(scale*1.4)
  actual.onclick=()=>resize(1)
  fit.onclick=()=>resize()
  close.onclick=()=>dialog.close()
  image.onclick=e=>{
    const rect=stage.getBoundingClientRect()
    resize(fitted?Math.max(1,scale*2):0,e.clientX-rect.left,e.clientY-rect.top)
  }
  const refit=()=>resize(fitted?0:scale)
  window.addEventListener('resize',refit)
  dialog.onclose=()=>{window.removeEventListener('resize',refit);dialog.remove()}
  dialog.showModal()
  image.onload=()=>resize()
  image.src=source.src
  resize()
}
function enableViewer(img){
  if(!img.closest('article'))return
  const open=document.createElement('button')
  open.className='expand'
  open.textContent='Развернуть изображение'
  open.onclick=img.onclick=()=>{if(img.naturalWidth)viewImage(img)}
  img.after(open)
  img.addEventListener('error',()=>open.remove())
}

async function render(){
  const current=++version
  forgetKey()
  const path=location.pathname
  const route=location.hash.slice(1)||(path.startsWith('/posts/')?'post/'+path.slice(7):path==='/login'?'login':path==='/blog'?'blog':'register')
  if(!['welcome','created'].includes(route))pendingKey=null
  document.querySelector('#viewer')?.close()
  window.scrollTo(0,0)
  document.body.className=''
  nav.innerHTML=user?'<a href="/blog">Блог</a><span class="signedIn">@'+esc(user.username)+'</span><button aria-label="Выйти" title="Выйти"><span>'+esc(user.username[0].toUpperCase())+'</span>Выйти</button>':'<a href="/login">Войти</a><a href="/registration">Регистрация</a>'
  if(user)nav.querySelector('button').onclick=()=>{session(null);registeredName='';nextPage='blog';go('login')}
  main.innerHTML='<section>Загрузка…</section>'
  try{
    if(route==='welcome'){
      if(!pendingKey || !user){
        history.replaceState(null,'',user?'/blog':'/login')
        return render()
      }
      editor()
      main.insertAdjacentHTML('afterbegin',
        '<div class="blogStart"><h1 tabindex="-1">Блог</h1>'+
        '<p>Напишите первую публикацию ниже или <a href="/blog">посмотрите другие записи</a>.</p></div>')
      showSuccessNotice(user.username)
      return
    }
    if(route==='created'){auth(true);forgetKey=showKey(main.querySelector('section'));return}
    if(route==='login'||route==='register')return auth(route==='register',route==='login'?registeredName:'')
    if(route==='new'||/^(post|edit)\/[0-9]+$/.test(route)){
      if(!user){nextPage=route;return auth(false,'','Войдите, чтобы продолжить.')}
      if(route==='new')return editor()
      const id=route.split('/')[1]
      const post=await api('posts/'+id)
      if(current!==version)return
      if(route.startsWith('edit/')&&user.id===post.authorId)return editor(post)
      main.innerHTML=card(post,true)
      if(post.content?.length>520 || post.content?.split('\n').length>10)main.querySelector('article').classList.add('long')
      const del=main.querySelector('button.danger')
      if(del)del.onclick=async()=>{
        if(!confirm('Удалить публикацию навсегда?'))return
        del.disabled=true
        try{await api('posts/'+id,'DELETE');go('blog')}
        catch(e){alert(problem(e));del.disabled=false}
      }
    }else{
      const posts=[...await api('posts')].sort((a,b)=>new Date(b.createdAt)-new Date(a.createdAt))
      if(current!==version)return
      main.innerHTML='<div class="row"><h1>Блог</h1><a class="btn write" href="#new"><span>+</span>Создать публикацию</a></div>'+
        (posts.length?'<div class="grid">'+posts.map(p=>card(p)).join('')+'</div>':'<section>Публикаций пока нет. Создайте первую запись.</section>')
    }
    const grid=main.querySelector('.grid')
    if(grid){
      const toggle=document.createElement('button')
      toggle.className='columns'
      function layout(two){
        grid.classList.toggle('two',two)
        toggle.textContent=two?'В одну колонку':'В две колонки'
      }
      layout(sessionStorage.getItem('columns')==='2')
      toggle.onclick=()=>{
        layout(!grid.classList.contains('two'))
        sessionStorage.setItem('columns',grid.classList.contains('two')?'2':'1')
      }
      grid.before(toggle)
    }
    main.querySelectorAll('img').forEach(img=>{
      img.onerror=()=>{img.outerHTML='<div class="cover">Без фотографии</div>'}
      if(img.complete&&!img.naturalWidth)img.onerror()
      else enableViewer(img)
    })
  }catch(e){
    if(current!==version)return
    if(e.status===401||e.status===403&&e.data?.error==='Необходимо авторизоваться'){
      session(null)
      nextPage=route
      return auth(false,'','Сеанс завершён. Войдите снова.')
    }
    main.innerHTML=back+'<section>'+esc(problem(e))+' <button>Повторить</button></section>'
    main.querySelector('button').onclick=render
  }
}
window.addEventListener('pageshow', event=>{
  if(!event.persisted)return
  user=JSON.parse(sessionStorage.getItem('user')||'null')
  render()
})
window.onpopstate=render
render()
