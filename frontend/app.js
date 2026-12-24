const main = document.querySelector('main')
const nav = document.querySelector('nav')
let user = JSON.parse(sessionStorage.getItem('user') || 'null')
let registeredName = ''
let nextPage = 'blog'
let version = 0
const esc = value => String(value ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const back = '<a class="back" href="#blog">← К блогу</a>'
function go(page) {
  if (location.hash === '#'+page) render()
  else location.hash = page
}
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
  return ({401:'Войдите снова, чтобы продолжить.',403:'Только автор может изменить публикацию.',404:'Публикация не найдена.'})[e.status] ||
    (typeof e.data?.message==='string' && e.data.message) || 'Не удалось выполнить запрос. Проверьте соединение и повторите попытку.'
}
const brand='<a class="brand" href="#register"><i></i>toptest</a>'
function field(name,title,type,placeholder,attrs='',value='',max=0){
  const options=' required name="'+name+'" placeholder="'+placeholder+'" '+attrs+(max?' maxlength="'+max+'"':'')
  const control=type==='textarea'?'<textarea '+options+'>'+esc(value)+'</textarea>':
    '<input type="'+type+'" '+options+' value="'+esc(value)+'">'
  return '<label><span>'+title+(max?'<output></output>':'')+'</span>'+control+'<b role="alert"></b></label>'
}
function photo(avatar){
  return '<label class="upload '+(avatar?'avatar':'')+'"><span>'+(avatar?'Добавить аватар':'Фотография')+'<em>Необязательно</em></span>'+
    '<input name="image" type="file" accept="image/*"><strong>Выбрать фото или скриншот<small>Можно вставить через Ctrl+V. Большие файлы сожмём до 2 МБ.</small></strong><b role="alert"></b></label><button type="button" class="resetPhoto" hidden>Убрать выбранный файл</button>'
}
async function preparePicture(file){
  if(!file?.size)throw Error('Файл пуст. Выберите другой снимок.')
  const img=new Image()
  const src=URL.createObjectURL(file)
  try{
    await new Promise((ok,fail)=>{
      img.onload=ok
      img.onerror=()=>fail(Error('Браузер не открыл этот файл. Попробуйте PNG, JPG или WebP.'))
      img.src=src
    })
    if(file.size<=2097152 && /^(image\/png|image\/jpeg)$/.test(file.type) && /\.(png|jpe?g)$/i.test(file.name))return file
    const canvas=document.createElement('canvas')
    const scale=Math.min(1,3200/Math.max(img.naturalWidth,img.naturalHeight))
    for(let i=0;i<7;i++){
      canvas.width=Math.max(1,Math.round(img.naturalWidth*scale*0.8**i))
      canvas.height=Math.max(1,Math.round(img.naturalHeight*scale*0.8**i))
      const ctx=canvas.getContext('2d')
      ctx.fillStyle='#fff'
      ctx.fillRect(0,0,canvas.width,canvas.height)
      ctx.drawImage(img,0,0,canvas.width,canvas.height)
      const blob=await new Promise(ok=>canvas.toBlob(ok,'image/jpeg',i?0.83:0.92))
      if(blob?.size && blob.size<=2097152)return new File([blob],'screenshot.jpg',{type:'image/jpeg'})
    }
    throw Error('Не удалось сжать снимок до 2 МБ. Выберите другой файл.')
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
  main.innerHTML=intro+'<form novalidate><h1>'+title+'</h1>'+body+'<b role="alert"></b><button aria-live="polite">'+submit+'</button>'+footer+'</form>'
  const f=main.querySelector('form')
  for(const out of f.querySelectorAll('output')){
    const input=out.parentElement.nextElementSibling
    input.oninput=()=>out.textContent=input.value.length+' / '+input.maxLength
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
    const messages={firstName:'Введите от 3 до 20 букв',lastName:'Введите от 3 до 20 букв',username:'От 3 до 20 латинских букв или цифр',phone:'Введите + и 11 цифр',birthDay:'Возраст от 18 до 100 лет',password:'Нужно 8–12 символов, оба регистра, цифра и спецсимвол'}
    for(const input of f.querySelectorAll('[required]')){
      if(!input.value.trim())error(input.name,'Заполните поле')
      else if(!input.validity.valid)error(input.name,messages[input.name]||'Проверьте значение')
    }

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
      if(login && e.status===401) error('password','Неверный логин или пароль')
      else if(Array.isArray(e.data?.message)){
        for(const item of e.data.message)error(item.path,({2:'Логин уже занят',4:'Телефон уже зарегистрирован'})[item.code]||item.message)
      } else if(e.status===401) {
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
  const names='minlength="3" maxlength="20" pattern="[А-Яа-яЁёA-Za-z]{3,20}"'
  const date = years=>{
    const d=new Date()
    d.setFullYear(d.getFullYear()-years)
    if(years===101)d.setDate(d.getDate()+1)
    return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')
  }
  document.body.className=register?'access register':'access'
  const intro='<aside>'+brand+'<h2>Создавайте публикации, находите интересное и общайтесь.</h2><div class="by"><i>М</i><div>Мария Иванова<small>Уже делится моментами</small></div></div></aside>'
  if(location.hash==='#created' && registeredName){
    main.innerHTML=intro+'<section><h1>Аккаунт создан</h1><p>Автоматический вход не удался. Войдите с логином <strong>'+esc(registeredName)+'</strong> и паролем, который вы указали при регистрации.</p><a class="btn" href="#login">Войти</a></section>'
    return
  }
  let body='<p>'+(register?'Присоединяйтесь к сообществу TopTest':notice||'Войдите, чтобы продолжить')+'</p>'
  if(register)body+='<div class="pair">'+field('firstName','Имя','text','Ваше имя',names)+field('lastName','Фамилия','text','Фамилия',names)+'</div>'
  body+=field('username','Логин','text',register?'От 3 до 20 символов':'Введите логин','autocomplete="username" pattern="[a-zA-Z0-9]{3,20}" maxlength="20"',username)
  if(register)body+='<div class="pair contact">'+field('phone','Номер телефона','tel','+7 (012) 345-67-89','pattern="[+][0-9]{11}"')+field('birthDay','Дата рождения','date','','min="'+date(101)+'" max="'+date(18)+'"')+'</div>'
  body+=field('password','Пароль','password',register?'От 8 до 12 символов':'Введите пароль',register?'autocomplete="new-password" pattern="(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[^a-zA-Z0-9]).{8,12}"':'autocomplete="current-password"')
  if(register)body+='<small>Латиница, оба регистра, цифра и спецсимвол</small>'+photo(true)
  const f=form(register?'Создать аккаунт':'С возвращением!',body,register?'Создать аккаунт':'Войти',
    '<footer>'+(register?'Уже есть аккаунт? <a href="#login">Войти</a>':'Нет аккаунта? <a href="#register">Зарегистрироваться</a>')+'</footer>',intro)
  if(register)f.elements.phone.oninput=e=>{e.target.value=e.target.value.replace(/[ ()-]/g,'')}
  bind(f,async (data,progress)=>{
    if(register){
      await api('registration','POST',data)
      progress('Аккаунт создан. Входим…')
      registeredName=data.get('username')
      nextPage='welcome'
      try{
        session(await api('login','POST',JSON.stringify({username:registeredName,password:data.get('password')})))
        registeredName=''
        nextPage='blog'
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
  if(!full)return '<a class="post" href="#post/'+Number(p.id)+'">'+by+picture+title+'<p>'+esc(p.description)+'</p></a>'
  return '<h1 class="desktop">Публикация</h1><a class="mobile" href="#blog">← Назад</a><article>'+by+picture+
    '<div class="story">'+title+'<p>'+esc(p.content)+'</p></div><div class="actions">'+
    (own?'<div class="row"><a href="#edit/'+Number(p.id)+'">Изменить</a><button class="danger">Удалить</button></div>':'')+
    '<a class="btn" href="#blog">Смотреть другие публикации</a></div></article>'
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
  const route=location.hash.slice(1)||'register'
  window.scrollTo(0,0)
  document.body.className=''
  nav.innerHTML=user?'<a href="#blog">Блог</a><span class="signedIn">@'+esc(user.username)+'</span><button aria-label="Выйти" title="Выйти">'+esc(user.username[0].toUpperCase())+'</button>':'<a href="#login">Войти</a><a href="#register">Регистрация</a>'
  if(user)nav.querySelector('button').onclick=()=>{session(null);registeredName='';nextPage='blog';go('login')}
  main.innerHTML='<section>Загрузка…</section>'
  try{
    if(route==='welcome'){
      if(!user){nextPage='welcome';return auth(false,registeredName)}
      editor()
      main.insertAdjacentHTML('afterbegin',
        '<div class="blogStart"><h1>Блог</h1>'+
        '<div class="successNotice" role="status" tabindex="-1">'+
        '<span aria-hidden="true">✓</span><div><h2>Аккаунт успешно создан!</h2>'+
        '<p>Вы вошли как <strong>@'+esc(user.username)+'</strong>.</p>'+
        '<p>Напишите первую публикацию ниже или <a href="#blog">посмотрите другие записи</a>.</p></div></div></div>')
      main.querySelector('.successNotice').focus({preventScroll:true})
      return
    }
    if(route==='created')return auth(true)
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
    main.querySelectorAll('img').forEach(img=>{
      img.onerror=()=>{img.outerHTML='<div class="cover">Без фотографии</div>'}
      if(img.complete&&!img.naturalWidth)img.onerror()
      else enableViewer(img)
    })
  }catch(e){
    if(current!==version)return
    if(e.status===401){session(null);nextPage=route;return go('login')}
    main.innerHTML=back+'<section>'+esc(problem(e))+' <button>Повторить</button></section>'
    main.querySelector('button').onclick=render
  }
}
window.onhashchange=render
render()
