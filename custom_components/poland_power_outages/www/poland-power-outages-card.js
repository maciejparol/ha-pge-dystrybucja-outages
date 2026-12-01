var L=globalThis,U=L.ShadowRoot&&(L.ShadyCSS===void 0||L.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,W=Symbol(),de=new WeakMap,C=class{constructor(e,t,s){if(this._$cssResult$=!0,s!==W)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=t}get styleSheet(){let e=this.o,t=this.t;if(U&&e===void 0){let s=t!==void 0&&t.length===1;s&&(e=de.get(t)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),s&&de.set(t,e))}return e}toString(){return this.cssText}},ce=o=>new C(typeof o=="string"?o:o+"",void 0,W),V=(o,...e)=>{let t=o.length===1?o[0]:e.reduce((s,i,n)=>s+(r=>{if(r._$cssResult$===!0)return r.cssText;if(typeof r=="number")return r;throw Error("Value passed to 'css' function must be a 'css' function result: "+r+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+o[n+1],o[0]);return new C(t,o,W)},le=(o,e)=>{if(U)o.adoptedStyleSheets=e.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of e){let s=document.createElement("style"),i=L.litNonce;i!==void 0&&s.setAttribute("nonce",i),s.textContent=t.cssText,o.appendChild(s)}},Z=U?o=>o:o=>o instanceof CSSStyleSheet?(e=>{let t="";for(let s of e.cssRules)t+=s.cssText;return ce(t)})(o):o;var{is:Ue,defineProperty:He,getOwnPropertyDescriptor:Ne,getOwnPropertyNames:Ie,getOwnPropertySymbols:je,getPrototypeOf:Be}=Object,H=globalThis,he=H.trustedTypes,Fe=he?he.emptyScript:"",Ke=H.reactiveElementPolyfillSupport,E=(o,e)=>o,q={toAttribute(o,e){switch(e){case Boolean:o=o?Fe:null;break;case Object:case Array:o=o==null?o:JSON.stringify(o)}return o},fromAttribute(o,e){let t=o;switch(e){case Boolean:t=o!==null;break;case Number:t=o===null?null:Number(o);break;case Object:case Array:try{t=JSON.parse(o)}catch{t=null}}return t}},ue=(o,e)=>!Ue(o,e),pe={attribute:!0,type:String,converter:q,reflect:!1,useDefault:!1,hasChanged:ue};Symbol.metadata??=Symbol("metadata"),H.litPropertyMetadata??=new WeakMap;var g=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,t=pe){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(e,t),!t.noAccessor){let s=Symbol(),i=this.getPropertyDescriptor(e,s,t);i!==void 0&&He(this.prototype,e,i)}}static getPropertyDescriptor(e,t,s){let{get:i,set:n}=Ne(this.prototype,e)??{get(){return this[t]},set(r){this[t]=r}};return{get:i,set(r){let d=i?.call(this);n?.call(this,r),this.requestUpdate(e,d,s)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??pe}static _$Ei(){if(this.hasOwnProperty(E("elementProperties")))return;let e=Be(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(E("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(E("properties"))){let t=this.properties,s=[...Ie(t),...je(t)];for(let i of s)this.createProperty(i,t[i])}let e=this[Symbol.metadata];if(e!==null){let t=litPropertyMetadata.get(e);if(t!==void 0)for(let[s,i]of t)this.elementProperties.set(s,i)}this._$Eh=new Map;for(let[t,s]of this.elementProperties){let i=this._$Eu(t,s);i!==void 0&&this._$Eh.set(i,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let t=[];if(Array.isArray(e)){let s=new Set(e.flat(1/0).reverse());for(let i of s)t.unshift(Z(i))}else e!==void 0&&t.push(Z(e));return t}static _$Eu(e,t){let s=t.attribute;return s===!1?void 0:typeof s=="string"?s:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,t=this.constructor.elementProperties;for(let s of t.keys())this.hasOwnProperty(s)&&(e.set(s,this[s]),delete this[s]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return le(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,t,s){this._$AK(e,s)}_$ET(e,t){let s=this.constructor.elementProperties.get(e),i=this.constructor._$Eu(e,s);if(i!==void 0&&s.reflect===!0){let n=(s.converter?.toAttribute!==void 0?s.converter:q).toAttribute(t,s.type);this._$Em=e,n==null?this.removeAttribute(i):this.setAttribute(i,n),this._$Em=null}}_$AK(e,t){let s=this.constructor,i=s._$Eh.get(e);if(i!==void 0&&this._$Em!==i){let n=s.getPropertyOptions(i),r=typeof n.converter=="function"?{fromAttribute:n.converter}:n.converter?.fromAttribute!==void 0?n.converter:q;this._$Em=i;let d=r.fromAttribute(t,n.type);this[i]=d??this._$Ej?.get(i)??d,this._$Em=null}}requestUpdate(e,t,s,i=!1,n){if(e!==void 0){let r=this.constructor;if(i===!1&&(n=this[e]),s??=r.getPropertyOptions(e),!((s.hasChanged??ue)(n,t)||s.useDefault&&s.reflect&&n===this._$Ej?.get(e)&&!this.hasAttribute(r._$Eu(e,s))))return;this.C(e,t,s)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,t,{useDefault:s,reflect:i,wrapped:n},r){s&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,r??t??this[e]),n!==!0||r!==void 0)||(this._$AL.has(e)||(this.hasUpdated||s||(t=void 0),this._$AL.set(e,t)),i===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[i,n]of this._$Ep)this[i]=n;this._$Ep=void 0}let s=this.constructor.elementProperties;if(s.size>0)for(let[i,n]of s){let{wrapped:r}=n,d=this[i];r!==!0||this._$AL.has(i)||d===void 0||this.C(i,void 0,n,d)}}let e=!1,t=this._$AL;try{e=this.shouldUpdate(t),e?(this.willUpdate(t),this._$EO?.forEach(s=>s.hostUpdate?.()),this.update(t)):this._$EM()}catch(s){throw e=!1,this._$EM(),s}e&&this._$AE(t)}willUpdate(e){}_$AE(e){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(e){}firstUpdated(e){}};g.elementStyles=[],g.shadowRootOptions={mode:"open"},g[E("elementProperties")]=new Map,g[E("finalized")]=new Map,Ke?.({ReactiveElement:g}),(H.reactiveElementVersions??=[]).push("2.1.2");var te=globalThis,me=o=>o,N=te.trustedTypes,ge=N?N.createPolicy("lit-html",{createHTML:o=>o}):void 0,we="$lit$",y=`lit$${Math.random().toFixed(9).slice(2)}$`,be="?"+y,We=`<${be}>`,w=document,T=()=>w.createComment(""),P=o=>o===null||typeof o!="object"&&typeof o!="function",se=Array.isArray,Ve=o=>se(o)||typeof o?.[Symbol.iterator]=="function",Y=`[ 	
\f\r]`,k=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,fe=/-->/g,ye=/>/g,_=RegExp(`>|${Y}(?:([^\\s"'>=/]+)(${Y}*=${Y}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),ve=/'/g,_e=/"/g,xe=/^(?:script|style|textarea|title)$/i,ie=o=>(e,...t)=>({_$litType$:o,strings:e,values:t}),u=ie(1),at=ie(2),dt=ie(3),b=Symbol.for("lit-noChange"),l=Symbol.for("lit-nothing"),$e=new WeakMap,$=w.createTreeWalker(w,129);function Ae(o,e){if(!se(o)||!o.hasOwnProperty("raw"))throw Error("invalid template strings array");return ge!==void 0?ge.createHTML(e):e}var Ze=(o,e)=>{let t=o.length-1,s=[],i,n=e===2?"<svg>":e===3?"<math>":"",r=k;for(let d=0;d<t;d++){let a=o[d],c,p,h=-1,m=0;for(;m<a.length&&(r.lastIndex=m,p=r.exec(a),p!==null);)m=r.lastIndex,r===k?p[1]==="!--"?r=fe:p[1]!==void 0?r=ye:p[2]!==void 0?(xe.test(p[2])&&(i=RegExp("</"+p[2],"g")),r=_):p[3]!==void 0&&(r=_):r===_?p[0]===">"?(r=i??k,h=-1):p[1]===void 0?h=-2:(h=r.lastIndex-p[2].length,c=p[1],r=p[3]===void 0?_:p[3]==='"'?_e:ve):r===_e||r===ve?r=_:r===fe||r===ye?r=k:(r=_,i=void 0);let f=r===_&&o[d+1].startsWith("/>")?" ":"";n+=r===k?a+We:h>=0?(s.push(c),a.slice(0,h)+we+a.slice(h)+y+f):a+y+(h===-2?d:f)}return[Ae(o,n+(o[t]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),s]},D=class o{constructor({strings:e,_$litType$:t},s){let i;this.parts=[];let n=0,r=0,d=e.length-1,a=this.parts,[c,p]=Ze(e,t);if(this.el=o.createElement(c,s),$.currentNode=this.el.content,t===2||t===3){let h=this.el.content.firstChild;h.replaceWith(...h.childNodes)}for(;(i=$.nextNode())!==null&&a.length<d;){if(i.nodeType===1){if(i.hasAttributes())for(let h of i.getAttributeNames())if(h.endsWith(we)){let m=p[r++],f=i.getAttribute(h).split(y),M=/([.?@])?(.*)/.exec(m);a.push({type:1,index:n,name:M[2],strings:f,ctor:M[1]==="."?J:M[1]==="?"?X:M[1]==="@"?Q:S}),i.removeAttribute(h)}else h.startsWith(y)&&(a.push({type:6,index:n}),i.removeAttribute(h));if(xe.test(i.tagName)){let h=i.textContent.split(y),m=h.length-1;if(m>0){i.textContent=N?N.emptyScript:"";for(let f=0;f<m;f++)i.append(h[f],T()),$.nextNode(),a.push({type:2,index:++n});i.append(h[m],T())}}}else if(i.nodeType===8)if(i.data===be)a.push({type:2,index:n});else{let h=-1;for(;(h=i.data.indexOf(y,h+1))!==-1;)a.push({type:7,index:n}),h+=y.length-1}n++}}static createElement(e,t){let s=w.createElement("template");return s.innerHTML=e,s}};function A(o,e,t=o,s){if(e===b)return e;let i=s!==void 0?t._$Co?.[s]:t._$Cl,n=P(e)?void 0:e._$litDirective$;return i?.constructor!==n&&(i?._$AO?.(!1),n===void 0?i=void 0:(i=new n(o),i._$AT(o,t,s)),s!==void 0?(t._$Co??=[])[s]=i:t._$Cl=i),i!==void 0&&(e=A(o,i._$AS(o,e.values),i,s)),e}var G=class{constructor(e,t){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:t},parts:s}=this._$AD,i=(e?.creationScope??w).importNode(t,!0);$.currentNode=i;let n=$.nextNode(),r=0,d=0,a=s[0];for(;a!==void 0;){if(r===a.index){let c;a.type===2?c=new O(n,n.nextSibling,this,e):a.type===1?c=new a.ctor(n,a.name,a.strings,this,e):a.type===6&&(c=new ee(n,this,e)),this._$AV.push(c),a=s[++d]}r!==a?.index&&(n=$.nextNode(),r++)}return $.currentNode=w,i}p(e){let t=0;for(let s of this._$AV)s!==void 0&&(s.strings!==void 0?(s._$AI(e,s,t),t+=s.strings.length-2):s._$AI(e[t])),t++}},O=class o{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,t,s,i){this.type=2,this._$AH=l,this._$AN=void 0,this._$AA=e,this._$AB=t,this._$AM=s,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,t=this._$AM;return t!==void 0&&e?.nodeType===11&&(e=t.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,t=this){e=A(this,e,t),P(e)?e===l||e==null||e===""?(this._$AH!==l&&this._$AR(),this._$AH=l):e!==this._$AH&&e!==b&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):Ve(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==l&&P(this._$AH)?this._$AA.nextSibling.data=e:this.T(w.createTextNode(e)),this._$AH=e}$(e){let{values:t,_$litType$:s}=e,i=typeof s=="number"?this._$AC(e):(s.el===void 0&&(s.el=D.createElement(Ae(s.h,s.h[0]),this.options)),s);if(this._$AH?._$AD===i)this._$AH.p(t);else{let n=new G(i,this),r=n.u(this.options);n.p(t),this.T(r),this._$AH=n}}_$AC(e){let t=$e.get(e.strings);return t===void 0&&$e.set(e.strings,t=new D(e)),t}k(e){se(this._$AH)||(this._$AH=[],this._$AR());let t=this._$AH,s,i=0;for(let n of e)i===t.length?t.push(s=new o(this.O(T()),this.O(T()),this,this.options)):s=t[i],s._$AI(n),i++;i<t.length&&(this._$AR(s&&s._$AB.nextSibling,i),t.length=i)}_$AR(e=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);e!==this._$AB;){let s=me(e).nextSibling;me(e).remove(),e=s}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},S=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,t,s,i,n){this.type=1,this._$AH=l,this._$AN=void 0,this.element=e,this.name=t,this._$AM=i,this.options=n,s.length>2||s[0]!==""||s[1]!==""?(this._$AH=Array(s.length-1).fill(new String),this.strings=s):this._$AH=l}_$AI(e,t=this,s,i){let n=this.strings,r=!1;if(n===void 0)e=A(this,e,t,0),r=!P(e)||e!==this._$AH&&e!==b,r&&(this._$AH=e);else{let d=e,a,c;for(e=n[0],a=0;a<n.length-1;a++)c=A(this,d[s+a],t,a),c===b&&(c=this._$AH[a]),r||=!P(c)||c!==this._$AH[a],c===l?e=l:e!==l&&(e+=(c??"")+n[a+1]),this._$AH[a]=c}r&&!i&&this.j(e)}j(e){e===l?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},J=class extends S{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===l?void 0:e}},X=class extends S{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==l)}},Q=class extends S{constructor(e,t,s,i,n){super(e,t,s,i,n),this.type=5}_$AI(e,t=this){if((e=A(this,e,t,0)??l)===b)return;let s=this._$AH,i=e===l&&s!==l||e.capture!==s.capture||e.once!==s.once||e.passive!==s.passive,n=e!==l&&(s===l||i);i&&this.element.removeEventListener(this.name,this,s),n&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},ee=class{constructor(e,t,s){this.element=e,this.type=6,this._$AN=void 0,this._$AM=t,this.options=s}get _$AU(){return this._$AM._$AU}_$AI(e){A(this,e)}};var qe=te.litHtmlPolyfillSupport;qe?.(D,O),(te.litHtmlVersions??=[]).push("3.3.3");var Se=(o,e,t)=>{let s=t?.renderBefore??e,i=s._$litPart$;if(i===void 0){let n=t?.renderBefore??null;s._$litPart$=i=new O(e.insertBefore(T(),n),n,void 0,t??{})}return i._$AI(o),i};var oe=globalThis,v=class extends g{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=Se(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return b}};v._$litElement$=!0,v.finalized=!0,oe.litElementHydrateSupport?.({LitElement:v});var Ye=oe.litElementPolyfillSupport;Ye?.({LitElement:v});(oe.litElementVersions??=[]).push("4.2.2");var I=class{language;timeZone;time;day;isoDay;relative;constructor(e){this.language=e.locale.language||e.language,this.timeZone=e.locale.time_zone==="local"?void 0:e.config.time_zone;let t={12:"h12",24:"h23"},s=e.locale.time_format==="12"||e.locale.time_format==="24"?t[e.locale.time_format]:void 0,i=(s??new Intl.DateTimeFormat(this.language,{hour:"numeric"}).resolvedOptions().hourCycle)==="h12"||new Intl.DateTimeFormat(this.language,{hour:"numeric",hourCycle:s}).resolvedOptions().hourCycle==="h11";this.time=new Intl.DateTimeFormat(this.language,{hour:i?"numeric":"2-digit",minute:"2-digit",timeZone:this.timeZone,...s?{hourCycle:s}:{}}),this.day=new Intl.DateTimeFormat(this.language,{weekday:"short",day:"numeric",month:"short",timeZone:this.timeZone}),this.isoDay=new Intl.DateTimeFormat("en-CA",{timeZone:this.timeZone}),this.relative=new Intl.RelativeTimeFormat(this.language,{numeric:"auto"})}formatTime(e){return this.time.format(e)}daysBetween(e,t){let s=i=>Date.parse(this.isoDay.format(i));return Math.round((s(t)-s(e))/(24*36e5))}formatDay(e,t){let s=this.daysBetween(t,e);return s===0||s===1?this.relative.format(s,"day"):this.day.format(e)}formatRange(e,t,s,i){let n=this.formatTime(e);if(t===null)return`${n} – ${i}`;let r=this.formatTime(t);return this.daysBetween(e,t)===0?`${n}–${r}`:`${n} – ${this.formatDay(t,s)} ${r}`}formatRelative(e,t){let s=e.getTime()-t.getTime();if(Math.abs(s)<36e5)return this.relative.format(Math.round(s/6e4),"minute");let i=this.daysBetween(t,e);return i===0?this.relative.format(Math.round(s/36e5),"hour"):this.relative.format(i,"day")}};var R="poland_power_outages",j=o=>{let e=new Map;for(let t of Object.values(o.entities)){if(t?.platform!==R||!t.device_id)continue;let s=o.devices[t.device_id];e.set(t.device_id,s?.name_by_user??s?.name??t.device_id)}return new Map([...e].sort(([,t],[,s])=>t.localeCompare(s)))},B=(o,e,t)=>Object.values(o.entities).find(s=>s?.platform===R&&s.device_id===e&&s.translation_key===t&&!s.hidden)?.entity_id;var Ce={"card.description":"Power outages and failures at a watched address in Poland.","strategy.description":"A ready-made dashboard with every watched address.",loading:"Loading…","error.no_device":"Choose a watched address in the card settings.","error.not_found":"This watched address is not available.","status.on":"Power on","status.failure":"Power failure","status.planned":"Planned outage in progress","status.unknown":"Power outage","status.restoration":"Power expected back {when}","status.no_estimate":"No estimate when power returns","status.next":"Next planned outage {when}","status.none":"No outages announced","kind.planned":"Planned outage","kind.failure":"Failure","kind.unknown":"Outage","proximity.address":"This address","proximity.street":"Whole street","proximity.locality":"Whole locality","proximity.uncertain":"Possibly this address","proximity.same_street":"Same street","proximity.same_locality":"Same locality","proximity.same_commune":"Same commune",ongoing:"ongoing","end.unknown":"end unknown",more:"+{count} more",updated:"As of {time}","area.region":"Region {name}","area.commune":"Commune {name}",stale:"Not refreshed; as of {time}","link.operator":"Outages on the {operator} website","status.details":"Show details","editor.device_id":"Address","editor.title":"Title","editor.max_items":"Maximum number of outages listed","editor.show_addresses":"Show the affected addresses","dashboard.title":"Power outages","dashboard.calendar":"Calendar","dashboard.empty":"No address is watched yet. Add one in Settings → Devices & services → Add integration → Power Outages Poland."},Ge={"card.description":"Wyłączenia prądu i awarie pod obserwowanym adresem w Polsce.","strategy.description":"Gotowy dashboard ze wszystkimi obserwowanymi adresami.",loading:"Wczytywanie…","error.no_device":"Wybierz obserwowany adres w ustawieniach karty.","error.not_found":"Ten obserwowany adres jest niedostępny.","status.on":"Prąd jest","status.failure":"Awaria zasilania","status.planned":"Trwa planowane wyłączenie","status.unknown":"Brak prądu","status.restoration":"Przewidywany powrót prądu {when}","status.no_estimate":"Brak prognozy powrotu prądu","status.next":"Następne planowane wyłączenie {when}","status.none":"Brak zapowiedzianych wyłączeń","kind.planned":"Planowane wyłączenie","kind.failure":"Awaria","kind.unknown":"Wyłączenie","proximity.address":"Ten adres","proximity.street":"Cała ulica","proximity.locality":"Cała miejscowość","proximity.uncertain":"Możliwe, że ten adres","proximity.same_street":"Ta sama ulica","proximity.same_locality":"Ta sama miejscowość","proximity.same_commune":"Ta sama gmina",ongoing:"trwa","end.unknown":"koniec nieznany",more:"+{count} więcej",updated:"Stan na {time}","area.region":"Rejon {name}","area.commune":"Gmina {name}",stale:"Nieodświeżone; stan na {time}","link.operator":"Wyłączenia na stronie {operator}","status.details":"Pokaż szczegóły","editor.device_id":"Adres","editor.title":"Tytuł","editor.max_items":"Maksymalna liczba wyłączeń na liście","editor.show_addresses":"Pokazuj objęte adresy","dashboard.title":"Wyłączenia prądu","dashboard.calendar":"Kalendarz","dashboard.empty":"Żaden adres nie jest jeszcze obserwowany. Dodaj go w Ustawienia → Urządzenia oraz usługi → Dodaj integrację → Power Outages Poland."},Je={en:Ce,pl:Ge},x=o=>{let e=Je[(o??"en").split("-")[0]??"en"]??Ce;return(t,s)=>e[t].replace(/\{(\w+)\}/g,(i,n)=>s&&n in s?String(s[n]):i)};var Xe=new Set(["address","street","locality","uncertain"]),Ee=o=>Xe.has(o.proximity),ne=(o,e)=>o.start<=e&&(o.end===null||e<o.end),Te=(o,e)=>o.outages.filter(t=>!t.revoked).flatMap(t=>t.windows.map(s=>({outage:t,start:new Date(s.start),end:s.end===null?null:new Date(s.end)}))).filter(t=>t.end===null||t.end>e).sort((t,s)=>t.start.getTime()-s.start.getTime()),re=(o,e)=>{let t=Te(o,e),s=t.filter(r=>ne(r,e)&&Ee(r.outage)),[i]=s;if(i){let r=s.map(c=>c.end),d=r.includes(null)?null:new Date(Math.max(...r.map(c=>c?.getTime()??0)));return{power:"off",kind:(s.find(c=>c.outage.kind==="failure")??i).outage.kind,active:s,restoration:d}}return{power:"on",next:t.find(r=>r.start>e&&Ee(r.outage))}},ke=o=>`${o.outage.id}@${String(o.start.getTime())}`,Pe=(o,e)=>{let t=re(o,e),s=new Set(t.power==="off"?t.active.map(ke):[]);return Te(o,e).filter(i=>!s.has(ke(i)))};var De=V`
  ha-card {
    overflow: hidden;
  }
  .ok {
    --tone: var(--success-color, #43a047);
  }
  .warning {
    --tone: var(--warning-color, #ffa600);
  }
  .error {
    --tone: var(--error-color, #db4437);
  }
  .status {
    display: flex;
    gap: 16px;
    align-items: center;
    padding: 16px;
    cursor: pointer;
    outline: none;
  }
  .status:focus-visible {
    background: var(--secondary-background-color);
  }
  .badge {
    flex: none;
    display: grid;
    place-items: center;
    width: 48px;
    height: 48px;
    border-radius: 50%;
    color: var(--tone);
    background: color-mix(in srgb, var(--tone) 18%, transparent);
  }
  .title {
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-s, 12px);
    letter-spacing: 0.4px;
  }
  .headline {
    color: var(--primary-text-color);
    font-size: var(--ha-font-size-xl, 20px);
    font-weight: var(--ha-font-weight-medium, 500);
    line-height: 1.3;
  }
  .detail {
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-m, 14px);
  }
  ul {
    margin: 0;
    padding: 0 16px;
    list-style: none;
  }
  li {
    display: flex;
    gap: 12px;
    padding: 10px 0;
    border-top: 1px solid var(--divider-color);
  }
  li ha-icon {
    flex: none;
    color: var(--secondary-text-color);
  }
  li.failure ha-icon {
    color: var(--error-color, #db4437);
  }
  li.active ha-icon {
    color: var(--warning-color, #ffa600);
  }
  .when {
    color: var(--primary-text-color);
    font-size: var(--ha-font-size-m, 14px);
  }
  .what,
  .addresses {
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-s, 12px);
  }
  .chip {
    display: inline-block;
    margin-inline-start: 6px;
    padding: 0 8px;
    border-radius: 9px;
    background: var(--secondary-background-color);
    color: var(--primary-text-color);
  }
  .addresses {
    margin-top: 2px;
  }
  .more {
    padding: 0 16px 8px 52px;
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-s, 12px);
  }
  .footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    padding: 4px 8px 4px 16px;
    border-top: 1px solid var(--divider-color);
    color: var(--secondary-text-color);
    font-size: var(--ha-font-size-s, 12px);
  }
  .footer a {
    display: grid;
    place-items: center;
    width: 36px;
    height: 36px;
    color: var(--secondary-text-color);
    --mdc-icon-size: 18px;
  }
  .footer .stale {
    color: var(--warning-color, #ffa600);
  }
  .message {
    padding: 16px;
    color: var(--secondary-text-color);
  }
`;var z="poland-power-outages-card",Qe=3e4,et=2e3,Oe=5,tt={planned:"mdi:calendar-clock",failure:"mdi:flash-alert",unknown:"mdi:transmission-tower-off"},F=class extends v{static styles=De;static properties={hass:{attribute:!1},config:{state:!0},data:{state:!0},error:{state:!0},now:{state:!0}};unsubscribe;subscribedTo;failedFor;clock;retry;constructor(){super(),this.now=new Date}static getConfigForm(){let e=x(document.documentElement.lang);return{schema:[{name:"device_id",required:!0,selector:{device:{filter:{integration:R}}}},{name:"title",selector:{text:{}}},{name:"max_items",selector:{number:{min:1,max:20,mode:"box"}}},{name:"show_addresses",selector:{boolean:{}}}],computeLabel:t=>e(`editor.${t.name}`)}}static getStubConfig(e){let[t]=j(e).keys();return{device_id:t??""}}setConfig(e){this.config=e}getCardSize(){return 2+Math.min(this.config?.max_items??Oe,5)}getGridOptions(){return{columns:12,min_columns:6}}connectedCallback(){super.connectedCallback(),this.clock=window.setInterval(()=>{this.now=new Date},Qe),this.subscribe()}disconnectedCallback(){super.disconnectedCallback(),window.clearInterval(this.clock),window.clearTimeout(this.retry),this.stopSubscription()}willUpdate(e){(e.has("hass")||e.has("config"))&&this.subscribe()}subscribe(){if(!this.hass||!this.config||!this.isConnected)return;let e=this.config.device_id;if(!e){this.stopSubscription(),this.error="no_device";return}if(this.subscribedTo===e||this.failedFor===e)return;this.stopSubscription(),this.subscribedTo=e,this.failedFor=void 0,this.error=void 0,this.data=void 0;let t=this.hass.connection.subscribeMessage(s=>{this.receive(s)},{type:`${R}/subscribe_outages`,device_id:e});this.unsubscribe=t,t.catch(()=>{this.unsubscribe===t&&(this.unsubscribe=void 0,this.subscribedTo=void 0,this.failedFor=e,this.error="not_found")})}receive(e){if("reload"in e){this.stopSubscription(),this.retry=window.setTimeout(()=>{this.subscribe()},et);return}this.data=e,this.now=new Date}stopSubscription(){let e=this.unsubscribe;this.unsubscribe=void 0,this.subscribedTo=void 0,e?.then(t=>t()).catch(()=>{})}render(){if(!this.config||!this.hass)return l;let e=x(this.hass.locale.language);if(this.error)return this.renderMessage(e(`error.${this.error}`));if(!this.data)return this.renderMessage(e("loading"));let t=this.data,s=new I(this.hass),i=Pe(t,this.now),n=this.config.max_items??Oe;return u`
      <ha-card>
        ${this.renderStatus(re(t,this.now),t,s,e)}
        ${i.length>0?u`<ul>
                ${i.slice(0,n).map(r=>this.renderSlot(r,s,e))}
              </ul>`:l}
        ${i.length>n?u`<div class="more">${e("more",{count:i.length-n})}</div>`:l}
        ${this.renderFooter(t,s,e)}
      </ha-card>
    `}renderMessage(e){return u`<ha-card><div class="message">${e}</div></ha-card>`}renderStatus(e,t,s,i){let n=this.config?.title??t.title,r,d,a,c;if(e.power==="off")r=e.kind==="failure"?"error":"warning",d=e.kind==="failure"?"mdi:flash-alert":"mdi:transmission-tower-off",a=i(`status.${e.kind}`),c=e.restoration?i("status.restoration",{when:this.when(e.restoration,s)}):i("status.no_estimate");else{r="ok",d="mdi:transmission-tower",a=i("status.on");let p=e.next;c=p?i("status.next",{when:`${s.formatDay(p.start,this.now)}, ${s.formatRange(p.start,p.end,this.now,i("end.unknown"))}`}):i("status.none")}return u`
      <div
        class="status ${r}"
        role="button"
        tabindex="0"
        aria-label=${i("status.details")}
        @click=${this.showDetails}
        @keydown=${this.showDetailsOnKey}
      >
        <div class="badge"><ha-icon .icon=${d}></ha-icon></div>
        <div>
          <div class="title">${n}</div>
          <div class="headline">${a}</div>
          <div class="detail">${c}</div>
        </div>
      </div>
    `}showDetails=()=>{let e=this.config?.device_id,t=this.hass&&e?B(this.hass,e,"power_outage"):void 0;t&&this.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId:t},bubbles:!0,composed:!0}))};showDetailsOnKey=e=>{(e.key==="Enter"||e.key===" ")&&(e.preventDefault(),this.showDetails())};when(e,t){return`${t.daysBetween(this.now,e)===0?t.formatTime(e):`${t.formatDay(e,this.now)} ${t.formatTime(e)}`} (${t.formatRelative(e,this.now)})`}renderSlot(e,t,s){let{outage:i}=e,n=ne(e,this.now),r=t.formatDay(e.start,this.now),d=t.formatRelative(e.start,this.now);return u`
      <li class="${i.kind} ${n?"active":""}">
        <ha-icon .icon=${tt[i.kind]}></ha-icon>
        <div>
          <div class="when">
            ${r},
            ${t.formatRange(e.start,e.end,this.now,s("end.unknown"))}
          </div>
          <div class="what">
            ${s(`kind.${i.kind}`)}${n?` · ${s("ongoing")}`:d===r?l:` · ${d}`}
            ${i.proximity==="address"?l:u`<span class="chip">${s(`proximity.${i.proximity}`)}</span>`}
          </div>
          ${this.config?.show_addresses?u`<div class="addresses">
                  ${i.addresses.length?i.addresses.map(a=>[[a.city,a.street].filter(Boolean).join(", "),a.numbers].filter(Boolean).join(": ")).join(" · "):i.description}
                </div>`:l}
        </div>
      </li>
    `}renderFooter(e,t,s){let i=new Date(e.fetched_at),n=t.daysBetween(i,this.now)===0?t.formatTime(i):`${t.formatDay(i,this.now)} ${t.formatTime(i)}`;return u`
      <div class="footer">
        <span>
          <span class="operator">${e.operator.name}</span> ·
          ${e.area?u`<span class="area"
                    >${s(`area.${e.area.kind}`,{name:e.area.name})}</span
                  >
                  · `:l}
          ${e.last_update_success?s("updated",{time:n}):u`<span class="stale">${s("stale",{time:n})}</span>`}
        </span>
        <a
          href=${e.operator.page}
          target="_blank"
          rel="noreferrer"
          title=${s("link.operator",{operator:e.operator.name})}
          aria-label=${s("link.operator",{operator:e.operator.name})}
          ><ha-icon icon="mdi:open-in-new"></ha-icon
        ></a>
      </div>
    `}};var ae="poland-power-outages",st=o=>{let e=x(o.locale.language),t=j(o),s=[...t.keys()].map(n=>({type:"grid",cards:[{type:`custom:${z}`,device_id:n,grid_options:{columns:"full"}}]})),i=[...t.keys()].flatMap(n=>{let r=B(o,n,"outages");return r?[r]:[]});return i.length>0&&s.push({type:"grid",cards:[{type:"heading",heading:e("dashboard.calendar"),icon:"mdi:calendar-alert"},{type:"calendar",entities:i,initial_view:"listWeek"}]}),s.length===0&&s.push({type:"grid",cards:[{type:"markdown",content:e("dashboard.empty")}]}),{title:e("dashboard.title"),views:[{title:e("dashboard.title"),path:"outages",icon:"mdi:transmission-tower",type:"sections",max_columns:3,sections:s}]}},K=class extends HTMLElement{static registryDependencies=["entities","devices"];static generate(e,t){return Promise.resolve(st(t))}};var Re="https://github.com/maciejparol/ha-poland-power-outages",ze=(o,e)=>{customElements.get(o)||customElements.define(o,e)},Me=(o,e)=>{o.some(t=>t.type===e.type)||o.push(e)};ze(z,F);ze(`ll-strategy-dashboard-${ae}`,K);var Le=x(document.documentElement.lang||navigator.language);window.customCards??=[];Me(window.customCards,{type:z,name:"Power Outages Poland",description:Le("card.description"),preview:!0,documentationURL:Re});window.customStrategies??=[];Me(window.customStrategies,{type:ae,strategyType:"dashboard",name:"Power Outages Poland",description:Le("strategy.description"),documentationURL:Re});console.info("Power Outages Poland card 0.1.0");
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
