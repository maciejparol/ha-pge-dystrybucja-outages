var L=globalThis,U=L.ShadowRoot&&(L.ShadyCSS===void 0||L.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,K=Symbol(),ce=new WeakMap,E=class{constructor(e,t,s){if(this._$cssResult$=!0,s!==K)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=t}get styleSheet(){let e=this.o,t=this.t;if(U&&e===void 0){let s=t!==void 0&&t.length===1;s&&(e=ce.get(t)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),s&&ce.set(t,e))}return e}toString(){return this.cssText}},de=n=>new E(typeof n=="string"?n:n+"",void 0,K),W=(n,...e)=>{let t=n.length===1?n[0]:e.reduce((s,i,o)=>s+(r=>{if(r._$cssResult$===!0)return r.cssText;if(typeof r=="number")return r;throw Error("Value passed to 'css' function must be a 'css' function result: "+r+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+n[o+1],n[0]);return new E(t,n,K)},le=(n,e)=>{if(U)n.adoptedStyleSheets=e.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of e){let s=document.createElement("style"),i=L.litNonce;i!==void 0&&s.setAttribute("nonce",i),s.textContent=t.cssText,n.appendChild(s)}},V=U?n=>n:n=>n instanceof CSSStyleSheet?(e=>{let t="";for(let s of e.cssRules)t+=s.cssText;return de(t)})(n):n;var{is:Ue,defineProperty:je,getOwnPropertyDescriptor:He,getOwnPropertyNames:Ne,getOwnPropertySymbols:Ie,getPrototypeOf:Be}=Object,j=globalThis,he=j.trustedTypes,Fe=he?he.emptyScript:"",Ge=j.reactiveElementPolyfillSupport,C=(n,e)=>n,Z={toAttribute(n,e){switch(e){case Boolean:n=n?Fe:null;break;case Object:case Array:n=n==null?n:JSON.stringify(n)}return n},fromAttribute(n,e){let t=n;switch(e){case Boolean:t=n!==null;break;case Number:t=n===null?null:Number(n);break;case Object:case Array:try{t=JSON.parse(n)}catch{t=null}}return t}},pe=(n,e)=>!Ue(n,e),ue={attribute:!0,type:String,converter:Z,reflect:!1,useDefault:!1,hasChanged:pe};Symbol.metadata??=Symbol("metadata"),j.litPropertyMetadata??=new WeakMap;var g=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,t=ue){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(e,t),!t.noAccessor){let s=Symbol(),i=this.getPropertyDescriptor(e,s,t);i!==void 0&&je(this.prototype,e,i)}}static getPropertyDescriptor(e,t,s){let{get:i,set:o}=He(this.prototype,e)??{get(){return this[t]},set(r){this[t]=r}};return{get:i,set(r){let c=i?.call(this);o?.call(this,r),this.requestUpdate(e,c,s)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??ue}static _$Ei(){if(this.hasOwnProperty(C("elementProperties")))return;let e=Be(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(C("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(C("properties"))){let t=this.properties,s=[...Ne(t),...Ie(t)];for(let i of s)this.createProperty(i,t[i])}let e=this[Symbol.metadata];if(e!==null){let t=litPropertyMetadata.get(e);if(t!==void 0)for(let[s,i]of t)this.elementProperties.set(s,i)}this._$Eh=new Map;for(let[t,s]of this.elementProperties){let i=this._$Eu(t,s);i!==void 0&&this._$Eh.set(i,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let t=[];if(Array.isArray(e)){let s=new Set(e.flat(1/0).reverse());for(let i of s)t.unshift(V(i))}else e!==void 0&&t.push(V(e));return t}static _$Eu(e,t){let s=t.attribute;return s===!1?void 0:typeof s=="string"?s:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,t=this.constructor.elementProperties;for(let s of t.keys())this.hasOwnProperty(s)&&(e.set(s,this[s]),delete this[s]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return le(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,t,s){this._$AK(e,s)}_$ET(e,t){let s=this.constructor.elementProperties.get(e),i=this.constructor._$Eu(e,s);if(i!==void 0&&s.reflect===!0){let o=(s.converter?.toAttribute!==void 0?s.converter:Z).toAttribute(t,s.type);this._$Em=e,o==null?this.removeAttribute(i):this.setAttribute(i,o),this._$Em=null}}_$AK(e,t){let s=this.constructor,i=s._$Eh.get(e);if(i!==void 0&&this._$Em!==i){let o=s.getPropertyOptions(i),r=typeof o.converter=="function"?{fromAttribute:o.converter}:o.converter?.fromAttribute!==void 0?o.converter:Z;this._$Em=i;let c=r.fromAttribute(t,o.type);this[i]=c??this._$Ej?.get(i)??c,this._$Em=null}}requestUpdate(e,t,s,i=!1,o){if(e!==void 0){let r=this.constructor;if(i===!1&&(o=this[e]),s??=r.getPropertyOptions(e),!((s.hasChanged??pe)(o,t)||s.useDefault&&s.reflect&&o===this._$Ej?.get(e)&&!this.hasAttribute(r._$Eu(e,s))))return;this.C(e,t,s)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,t,{useDefault:s,reflect:i,wrapped:o},r){s&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,r??t??this[e]),o!==!0||r!==void 0)||(this._$AL.has(e)||(this.hasUpdated||s||(t=void 0),this._$AL.set(e,t)),i===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[i,o]of this._$Ep)this[i]=o;this._$Ep=void 0}let s=this.constructor.elementProperties;if(s.size>0)for(let[i,o]of s){let{wrapped:r}=o,c=this[i];r!==!0||this._$AL.has(i)||c===void 0||this.C(i,void 0,o,c)}}let e=!1,t=this._$AL;try{e=this.shouldUpdate(t),e?(this.willUpdate(t),this._$EO?.forEach(s=>s.hostUpdate?.()),this.update(t)):this._$EM()}catch(s){throw e=!1,this._$EM(),s}e&&this._$AE(t)}willUpdate(e){}_$AE(e){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(e){}firstUpdated(e){}};g.elementStyles=[],g.shadowRootOptions={mode:"open"},g[C("elementProperties")]=new Map,g[C("finalized")]=new Map,Ge?.({ReactiveElement:g}),(j.reactiveElementVersions??=[]).push("2.1.2");var te=globalThis,me=n=>n,H=te.trustedTypes,ge=H?H.createPolicy("lit-html",{createHTML:n=>n}):void 0,we="$lit$",y=`lit$${Math.random().toFixed(9).slice(2)}$`,be="?"+y,Ke=`<${be}>`,w=document,k=()=>w.createComment(""),T=n=>n===null||typeof n!="object"&&typeof n!="function",se=Array.isArray,We=n=>se(n)||typeof n?.[Symbol.iterator]=="function",q=`[ 	
\f\r]`,D=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,fe=/-->/g,ye=/>/g,_=RegExp(`>|${q}(?:([^\\s"'>=/]+)(${q}*=${q}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),ve=/'/g,_e=/"/g,xe=/^(?:script|style|textarea|title)$/i,ie=n=>(e,...t)=>({_$litType$:n,strings:e,values:t}),p=ie(1),ct=ie(2),dt=ie(3),b=Symbol.for("lit-noChange"),l=Symbol.for("lit-nothing"),$e=new WeakMap,$=w.createTreeWalker(w,129);function Ae(n,e){if(!se(n)||!n.hasOwnProperty("raw"))throw Error("invalid template strings array");return ge!==void 0?ge.createHTML(e):e}var Ve=(n,e)=>{let t=n.length-1,s=[],i,o=e===2?"<svg>":e===3?"<math>":"",r=D;for(let c=0;c<t;c++){let a=n[c],d,u,h=-1,m=0;for(;m<a.length&&(r.lastIndex=m,u=r.exec(a),u!==null);)m=r.lastIndex,r===D?u[1]==="!--"?r=fe:u[1]!==void 0?r=ye:u[2]!==void 0?(xe.test(u[2])&&(i=RegExp("</"+u[2],"g")),r=_):u[3]!==void 0&&(r=_):r===_?u[0]===">"?(r=i??D,h=-1):u[1]===void 0?h=-2:(h=r.lastIndex-u[2].length,d=u[1],r=u[3]===void 0?_:u[3]==='"'?_e:ve):r===_e||r===ve?r=_:r===fe||r===ye?r=D:(r=_,i=void 0);let f=r===_&&n[c+1].startsWith("/>")?" ":"";o+=r===D?a+Ke:h>=0?(s.push(d),a.slice(0,h)+we+a.slice(h)+y+f):a+y+(h===-2?c:f)}return[Ae(n,o+(n[t]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),s]},P=class n{constructor({strings:e,_$litType$:t},s){let i;this.parts=[];let o=0,r=0,c=e.length-1,a=this.parts,[d,u]=Ve(e,t);if(this.el=n.createElement(d,s),$.currentNode=this.el.content,t===2||t===3){let h=this.el.content.firstChild;h.replaceWith(...h.childNodes)}for(;(i=$.nextNode())!==null&&a.length<c;){if(i.nodeType===1){if(i.hasAttributes())for(let h of i.getAttributeNames())if(h.endsWith(we)){let m=u[r++],f=i.getAttribute(h).split(y),M=/([.?@])?(.*)/.exec(m);a.push({type:1,index:o,name:M[2],strings:f,ctor:M[1]==="."?J:M[1]==="?"?X:M[1]==="@"?Q:S}),i.removeAttribute(h)}else h.startsWith(y)&&(a.push({type:6,index:o}),i.removeAttribute(h));if(xe.test(i.tagName)){let h=i.textContent.split(y),m=h.length-1;if(m>0){i.textContent=H?H.emptyScript:"";for(let f=0;f<m;f++)i.append(h[f],k()),$.nextNode(),a.push({type:2,index:++o});i.append(h[m],k())}}}else if(i.nodeType===8)if(i.data===be)a.push({type:2,index:o});else{let h=-1;for(;(h=i.data.indexOf(y,h+1))!==-1;)a.push({type:7,index:o}),h+=y.length-1}o++}}static createElement(e,t){let s=w.createElement("template");return s.innerHTML=e,s}};function A(n,e,t=n,s){if(e===b)return e;let i=s!==void 0?t._$Co?.[s]:t._$Cl,o=T(e)?void 0:e._$litDirective$;return i?.constructor!==o&&(i?._$AO?.(!1),o===void 0?i=void 0:(i=new o(n),i._$AT(n,t,s)),s!==void 0?(t._$Co??=[])[s]=i:t._$Cl=i),i!==void 0&&(e=A(n,i._$AS(n,e.values),i,s)),e}var Y=class{constructor(e,t){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:t},parts:s}=this._$AD,i=(e?.creationScope??w).importNode(t,!0);$.currentNode=i;let o=$.nextNode(),r=0,c=0,a=s[0];for(;a!==void 0;){if(r===a.index){let d;a.type===2?d=new R(o,o.nextSibling,this,e):a.type===1?d=new a.ctor(o,a.name,a.strings,this,e):a.type===6&&(d=new ee(o,this,e)),this._$AV.push(d),a=s[++c]}r!==a?.index&&(o=$.nextNode(),r++)}return $.currentNode=w,i}p(e){let t=0;for(let s of this._$AV)s!==void 0&&(s.strings!==void 0?(s._$AI(e,s,t),t+=s.strings.length-2):s._$AI(e[t])),t++}},R=class n{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,t,s,i){this.type=2,this._$AH=l,this._$AN=void 0,this._$AA=e,this._$AB=t,this._$AM=s,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,t=this._$AM;return t!==void 0&&e?.nodeType===11&&(e=t.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,t=this){e=A(this,e,t),T(e)?e===l||e==null||e===""?(this._$AH!==l&&this._$AR(),this._$AH=l):e!==this._$AH&&e!==b&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):We(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==l&&T(this._$AH)?this._$AA.nextSibling.data=e:this.T(w.createTextNode(e)),this._$AH=e}$(e){let{values:t,_$litType$:s}=e,i=typeof s=="number"?this._$AC(e):(s.el===void 0&&(s.el=P.createElement(Ae(s.h,s.h[0]),this.options)),s);if(this._$AH?._$AD===i)this._$AH.p(t);else{let o=new Y(i,this),r=o.u(this.options);o.p(t),this.T(r),this._$AH=o}}_$AC(e){let t=$e.get(e.strings);return t===void 0&&$e.set(e.strings,t=new P(e)),t}k(e){se(this._$AH)||(this._$AH=[],this._$AR());let t=this._$AH,s,i=0;for(let o of e)i===t.length?t.push(s=new n(this.O(k()),this.O(k()),this,this.options)):s=t[i],s._$AI(o),i++;i<t.length&&(this._$AR(s&&s._$AB.nextSibling,i),t.length=i)}_$AR(e=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);e!==this._$AB;){let s=me(e).nextSibling;me(e).remove(),e=s}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},S=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,t,s,i,o){this.type=1,this._$AH=l,this._$AN=void 0,this.element=e,this.name=t,this._$AM=i,this.options=o,s.length>2||s[0]!==""||s[1]!==""?(this._$AH=Array(s.length-1).fill(new String),this.strings=s):this._$AH=l}_$AI(e,t=this,s,i){let o=this.strings,r=!1;if(o===void 0)e=A(this,e,t,0),r=!T(e)||e!==this._$AH&&e!==b,r&&(this._$AH=e);else{let c=e,a,d;for(e=o[0],a=0;a<o.length-1;a++)d=A(this,c[s+a],t,a),d===b&&(d=this._$AH[a]),r||=!T(d)||d!==this._$AH[a],d===l?e=l:e!==l&&(e+=(d??"")+o[a+1]),this._$AH[a]=d}r&&!i&&this.j(e)}j(e){e===l?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},J=class extends S{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===l?void 0:e}},X=class extends S{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==l)}},Q=class extends S{constructor(e,t,s,i,o){super(e,t,s,i,o),this.type=5}_$AI(e,t=this){if((e=A(this,e,t,0)??l)===b)return;let s=this._$AH,i=e===l&&s!==l||e.capture!==s.capture||e.once!==s.once||e.passive!==s.passive,o=e!==l&&(s===l||i);i&&this.element.removeEventListener(this.name,this,s),o&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},ee=class{constructor(e,t,s){this.element=e,this.type=6,this._$AN=void 0,this._$AM=t,this.options=s}get _$AU(){return this._$AM._$AU}_$AI(e){A(this,e)}};var Ze=te.litHtmlPolyfillSupport;Ze?.(P,R),(te.litHtmlVersions??=[]).push("3.3.3");var Se=(n,e,t)=>{let s=t?.renderBefore??e,i=s._$litPart$;if(i===void 0){let o=t?.renderBefore??null;s._$litPart$=i=new R(e.insertBefore(k(),o),o,void 0,t??{})}return i._$AI(n),i};var ne=globalThis,v=class extends g{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=Se(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return b}};v._$litElement$=!0,v.finalized=!0,ne.litElementHydrateSupport?.({LitElement:v});var qe=ne.litElementPolyfillSupport;qe?.({LitElement:v});(ne.litElementVersions??=[]).push("4.2.2");var N=class{language;timeZone;time;day;isoDay;relative;constructor(e){this.language=e.locale.language||e.language,this.timeZone=e.locale.time_zone==="local"?void 0:e.config.time_zone;let t={12:"h12",24:"h23"},s=e.locale.time_format==="12"||e.locale.time_format==="24"?t[e.locale.time_format]:void 0,i=(s??new Intl.DateTimeFormat(this.language,{hour:"numeric"}).resolvedOptions().hourCycle)==="h12"||new Intl.DateTimeFormat(this.language,{hour:"numeric",hourCycle:s}).resolvedOptions().hourCycle==="h11";this.time=new Intl.DateTimeFormat(this.language,{hour:i?"numeric":"2-digit",minute:"2-digit",timeZone:this.timeZone,...s?{hourCycle:s}:{}}),this.day=new Intl.DateTimeFormat(this.language,{weekday:"short",day:"numeric",month:"short",timeZone:this.timeZone}),this.isoDay=new Intl.DateTimeFormat("en-CA",{timeZone:this.timeZone}),this.relative=new Intl.RelativeTimeFormat(this.language,{numeric:"auto"})}formatTime(e){return this.time.format(e)}daysBetween(e,t){let s=i=>Date.parse(this.isoDay.format(i));return Math.round((s(t)-s(e))/(24*36e5))}formatDay(e,t){let s=this.daysBetween(t,e);return s===0||s===1?this.relative.format(s,"day"):this.day.format(e)}formatRange(e,t,s,i){let o=this.formatTime(e);if(t===null)return`${o} – ${i}`;let r=this.formatTime(t);return this.daysBetween(e,t)===0?`${o}–${r}`:`${o} – ${this.formatDay(t,s)} ${r}`}formatRelative(e,t){let s=e.getTime()-t.getTime();if(Math.abs(s)<36e5)return this.relative.format(Math.round(s/6e4),"minute");let i=this.daysBetween(t,e);return i===0?this.relative.format(Math.round(s/36e5),"hour"):this.relative.format(i,"day")}};var O="pge_dystrybucja_outages",I=n=>{let e=new Map;for(let t of Object.values(n.entities)){if(t?.platform!==O||!t.device_id)continue;let s=n.devices[t.device_id];e.set(t.device_id,s?.name_by_user??s?.name??t.device_id)}return new Map([...e].sort(([,t],[,s])=>t.localeCompare(s)))},B=(n,e,t)=>Object.values(n.entities).find(s=>s?.platform===O&&s.device_id===e&&s.translation_key===t&&!s.hidden)?.entity_id;var Ee={"card.description":"Power outages and failures announced by PGE Dystrybucja for a watched address.","strategy.description":"A ready-made dashboard with every address watched by PGE Dystrybucja.",loading:"Loading…","error.no_device":"Choose a PGE Dystrybucja address in the card settings.","error.not_found":"This PGE Dystrybucja address is not available.","status.on":"Power on","status.failure":"Power failure","status.planned":"Planned outage in progress","status.unknown":"Power outage","status.restoration":"Power expected back {when}","status.no_estimate":"No estimate when power returns","status.next":"Next planned outage {when}","status.none":"No outages announced","kind.planned":"Planned outage","kind.failure":"Failure","kind.unknown":"Outage","proximity.address":"This address","proximity.street":"Whole street","proximity.locality":"Whole locality","proximity.uncertain":"Possibly this address","proximity.same_street":"Same street","proximity.same_locality":"Same locality","proximity.same_commune":"Same commune",ongoing:"ongoing","end.unknown":"end unknown",more:"+{count} more",updated:"As of {time}",region:"Region {name}",stale:"Not refreshed; as of {time}","link.pge":"Outages on the PGE Dystrybucja website","status.details":"Show details","editor.device_id":"Address","editor.title":"Title","editor.max_items":"Maximum number of outages listed","editor.show_addresses":"Show the affected addresses","dashboard.title":"Power outages","dashboard.calendar":"Calendar","dashboard.empty":"No address is watched yet. Add one in Settings → Devices & services → Add integration → PGE Dystrybucja Outages."},Ye={"card.description":"Wyłączenia prądu i awarie ogłaszane przez PGE Dystrybucja dla obserwowanego adresu.","strategy.description":"Gotowy dashboard ze wszystkimi adresami obserwowanymi w PGE Dystrybucja.",loading:"Wczytywanie…","error.no_device":"Wybierz adres PGE Dystrybucja w ustawieniach karty.","error.not_found":"Ten adres PGE Dystrybucja jest niedostępny.","status.on":"Prąd jest","status.failure":"Awaria zasilania","status.planned":"Trwa planowane wyłączenie","status.unknown":"Brak prądu","status.restoration":"Przewidywany powrót prądu {when}","status.no_estimate":"Brak prognozy powrotu prądu","status.next":"Następne planowane wyłączenie {when}","status.none":"Brak zapowiedzianych wyłączeń","kind.planned":"Planowane wyłączenie","kind.failure":"Awaria","kind.unknown":"Wyłączenie","proximity.address":"Ten adres","proximity.street":"Cała ulica","proximity.locality":"Cała miejscowość","proximity.uncertain":"Możliwe, że ten adres","proximity.same_street":"Ta sama ulica","proximity.same_locality":"Ta sama miejscowość","proximity.same_commune":"Ta sama gmina",ongoing:"trwa","end.unknown":"koniec nieznany",more:"+{count} więcej",updated:"Stan na {time}",region:"Rejon {name}",stale:"Nieodświeżone; stan na {time}","link.pge":"Wyłączenia na stronie PGE Dystrybucja","status.details":"Pokaż szczegóły","editor.device_id":"Adres","editor.title":"Tytuł","editor.max_items":"Maksymalna liczba wyłączeń na liście","editor.show_addresses":"Pokazuj objęte adresy","dashboard.title":"Wyłączenia prądu","dashboard.calendar":"Kalendarz","dashboard.empty":"Żaden adres nie jest jeszcze obserwowany. Dodaj go w Ustawienia → Urządzenia oraz usługi → Dodaj integrację → PGE Dystrybucja Outages."},Je={en:Ee,pl:Ye},x=n=>{let e=Je[(n??"en").split("-")[0]??"en"]??Ee;return(t,s)=>e[t].replace(/\{(\w+)\}/g,(i,o)=>s&&o in s?String(s[o]):i)};var Xe=new Set(["address","street","locality","uncertain"]),Ce=n=>Xe.has(n.proximity),oe=(n,e)=>n.start<=e&&(n.end===null||e<n.end),ke=(n,e)=>n.outages.filter(t=>!t.revoked).flatMap(t=>t.windows.map(s=>({outage:t,start:new Date(s.start),end:s.end===null?null:new Date(s.end)}))).filter(t=>t.end===null||t.end>e).sort((t,s)=>t.start.getTime()-s.start.getTime()),re=(n,e)=>{let t=ke(n,e),s=t.filter(r=>oe(r,e)&&Ce(r.outage)),[i]=s;if(i){let r=s.map(d=>d.end),c=r.includes(null)?null:new Date(Math.max(...r.map(d=>d?.getTime()??0)));return{power:"off",kind:(s.find(d=>d.outage.kind==="failure")??i).outage.kind,active:s,restoration:c}}return{power:"on",next:t.find(r=>r.start>e&&Ce(r.outage))}},De=n=>`${String(n.outage.id)}@${String(n.start.getTime())}`,Te=(n,e)=>{let t=re(n,e),s=new Set(t.power==="off"?t.active.map(De):[]);return ke(n,e).filter(i=>!s.has(De(i)))};var Pe=W`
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
`;var z="pge-dystrybucja-outages-card",Qe="https://pgedystrybucja.pl/wylaczenia/planowane-wylaczenia",et=3e4,tt=2e3,Re=5,st={planned:"mdi:calendar-clock",failure:"mdi:flash-alert",unknown:"mdi:transmission-tower-off"},F=class extends v{static styles=Pe;static properties={hass:{attribute:!1},config:{state:!0},data:{state:!0},error:{state:!0},now:{state:!0}};unsubscribe;subscribedTo;failedFor;clock;retry;constructor(){super(),this.now=new Date}static getConfigForm(){let e=x(document.documentElement.lang);return{schema:[{name:"device_id",required:!0,selector:{device:{filter:{integration:O}}}},{name:"title",selector:{text:{}}},{name:"max_items",selector:{number:{min:1,max:20,mode:"box"}}},{name:"show_addresses",selector:{boolean:{}}}],computeLabel:t=>e(`editor.${t.name}`)}}static getStubConfig(e){let[t]=I(e).keys();return{device_id:t??""}}setConfig(e){this.config=e}getCardSize(){return 2+Math.min(this.config?.max_items??Re,5)}getGridOptions(){return{columns:12,min_columns:6}}connectedCallback(){super.connectedCallback(),this.clock=window.setInterval(()=>{this.now=new Date},et),this.subscribe()}disconnectedCallback(){super.disconnectedCallback(),window.clearInterval(this.clock),window.clearTimeout(this.retry),this.stopSubscription()}willUpdate(e){(e.has("hass")||e.has("config"))&&this.subscribe()}subscribe(){if(!this.hass||!this.config||!this.isConnected)return;let e=this.config.device_id;if(!e){this.stopSubscription(),this.error="no_device";return}if(this.subscribedTo===e||this.failedFor===e)return;this.stopSubscription(),this.subscribedTo=e,this.failedFor=void 0,this.error=void 0,this.data=void 0;let t=this.hass.connection.subscribeMessage(s=>{this.receive(s)},{type:`${O}/subscribe_outages`,device_id:e});this.unsubscribe=t,t.catch(()=>{this.unsubscribe===t&&(this.unsubscribe=void 0,this.subscribedTo=void 0,this.failedFor=e,this.error="not_found")})}receive(e){if("reload"in e){this.stopSubscription(),this.retry=window.setTimeout(()=>{this.subscribe()},tt);return}this.data=e,this.now=new Date}stopSubscription(){let e=this.unsubscribe;this.unsubscribe=void 0,this.subscribedTo=void 0,e?.then(t=>t()).catch(()=>{})}render(){if(!this.config||!this.hass)return l;let e=x(this.hass.locale.language);if(this.error)return this.renderMessage(e(`error.${this.error}`));if(!this.data)return this.renderMessage(e("loading"));let t=this.data,s=new N(this.hass),i=Te(t,this.now),o=this.config.max_items??Re;return p`
      <ha-card>
        ${this.renderStatus(re(t,this.now),t,s,e)}
        ${i.length>0?p`<ul>
                ${i.slice(0,o).map(r=>this.renderSlot(r,s,e))}
              </ul>`:l}
        ${i.length>o?p`<div class="more">${e("more",{count:i.length-o})}</div>`:l}
        ${this.renderFooter(t,s,e)}
      </ha-card>
    `}renderMessage(e){return p`<ha-card><div class="message">${e}</div></ha-card>`}renderStatus(e,t,s,i){let o=this.config?.title??t.title,r,c,a,d;if(e.power==="off")r=e.kind==="failure"?"error":"warning",c=e.kind==="failure"?"mdi:flash-alert":"mdi:transmission-tower-off",a=i(`status.${e.kind}`),d=e.restoration?i("status.restoration",{when:this.when(e.restoration,s)}):i("status.no_estimate");else{r="ok",c="mdi:transmission-tower",a=i("status.on");let u=e.next;d=u?i("status.next",{when:`${s.formatDay(u.start,this.now)}, ${s.formatRange(u.start,u.end,this.now,i("end.unknown"))}`}):i("status.none")}return p`
      <div
        class="status ${r}"
        role="button"
        tabindex="0"
        aria-label=${i("status.details")}
        @click=${this.showDetails}
        @keydown=${this.showDetailsOnKey}
      >
        <div class="badge"><ha-icon .icon=${c}></ha-icon></div>
        <div>
          <div class="title">${o}</div>
          <div class="headline">${a}</div>
          <div class="detail">${d}</div>
        </div>
      </div>
    `}showDetails=()=>{let e=this.config?.device_id,t=this.hass&&e?B(this.hass,e,"power_outage"):void 0;t&&this.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId:t},bubbles:!0,composed:!0}))};showDetailsOnKey=e=>{(e.key==="Enter"||e.key===" ")&&(e.preventDefault(),this.showDetails())};when(e,t){return`${t.daysBetween(this.now,e)===0?t.formatTime(e):`${t.formatDay(e,this.now)} ${t.formatTime(e)}`} (${t.formatRelative(e,this.now)})`}renderSlot(e,t,s){let{outage:i}=e,o=oe(e,this.now),r=t.formatDay(e.start,this.now),c=t.formatRelative(e.start,this.now);return p`
      <li class="${i.kind} ${o?"active":""}">
        <ha-icon .icon=${st[i.kind]}></ha-icon>
        <div>
          <div class="when">
            ${r},
            ${t.formatRange(e.start,e.end,this.now,s("end.unknown"))}
          </div>
          <div class="what">
            ${s(`kind.${i.kind}`)}${o?` · ${s("ongoing")}`:c===r?l:` · ${c}`}
            ${i.proximity==="address"?l:p`<span class="chip">${s(`proximity.${i.proximity}`)}</span>`}
          </div>
          ${this.config?.show_addresses?p`<div class="addresses">
                  ${i.addresses.map(a=>[[a.city,a.street].filter(Boolean).join(", "),a.numbers].filter(Boolean).join(": ")).join(" · ")}
                </div>`:l}
        </div>
      </li>
    `}renderFooter(e,t,s){let i=new Date(e.fetched_at),o=t.daysBetween(i,this.now)===0?t.formatTime(i):`${t.formatDay(i,this.now)} ${t.formatTime(i)}`;return p`
      <div class="footer">
        <span>
          ${e.region?p`<span class="region">${s("region",{name:e.region})}</span>
                  · `:l}
          ${e.last_update_success?s("updated",{time:o}):p`<span class="stale">${s("stale",{time:o})}</span>`}
        </span>
        <a
          href=${Qe}
          target="_blank"
          rel="noreferrer"
          title=${s("link.pge")}
          aria-label=${s("link.pge")}
          ><ha-icon icon="mdi:open-in-new"></ha-icon
        ></a>
      </div>
    `}};var ae="pge-dystrybucja-outages",it=n=>{let e=x(n.locale.language),t=I(n),s=[...t.keys()].map(o=>({type:"grid",cards:[{type:`custom:${z}`,device_id:o,grid_options:{columns:"full"}}]})),i=[...t.keys()].flatMap(o=>{let r=B(n,o,"outages");return r?[r]:[]});return i.length>0&&s.push({type:"grid",cards:[{type:"heading",heading:e("dashboard.calendar"),icon:"mdi:calendar-alert"},{type:"calendar",entities:i,initial_view:"listWeek"}]}),s.length===0&&s.push({type:"grid",cards:[{type:"markdown",content:e("dashboard.empty")}]}),{title:e("dashboard.title"),views:[{title:e("dashboard.title"),path:"outages",icon:"mdi:transmission-tower",type:"sections",max_columns:3,sections:s}]}},G=class extends HTMLElement{static registryDependencies=["entities","devices"];static generate(e,t){return Promise.resolve(it(t))}};var Oe="https://github.com/maciejparol/ha-pge-dystrybucja-outages",ze=(n,e)=>{customElements.get(n)||customElements.define(n,e)},Me=(n,e)=>{n.some(t=>t.type===e.type)||n.push(e)};ze(z,F);ze(`ll-strategy-dashboard-${ae}`,G);var Le=x(document.documentElement.lang||navigator.language);window.customCards??=[];Me(window.customCards,{type:z,name:"PGE Dystrybucja Outages",description:Le("card.description"),preview:!0,documentationURL:Oe});window.customStrategies??=[];Me(window.customStrategies,{type:ae,strategyType:"dashboard",name:"PGE Dystrybucja Outages",description:Le("strategy.description"),documentationURL:Oe});console.info("PGE Dystrybucja Outages card 0.1.0");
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
