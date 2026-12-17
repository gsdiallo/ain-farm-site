"""Illustrations vectorielles originales AIN Farm — série « récolte des Niayes ».
Chaque visuel est autonome (viewBox 0 0 520 520), sans police ni ressource externe.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "static" / "img" / "produits"
OUT.mkdir(parents=True, exist_ok=True)


def svg(name, defs, art):
    doc = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 520" role="img" '
        f'aria-label="Illustration {name}"><defs>{defs}</defs>{art}</svg>'
    )
    (OUT / f"{name}.svg").write_text(doc, encoding="utf-8")


GRAIN = ''

# ---------------------------------------------------------------------------
# TOMATE
# ---------------------------------------------------------------------------
svg("tomate", """
<radialGradient id="t1" cx="35%" cy="28%" r="78%"><stop offset="0" stop-color="#F0784F"/><stop offset=".42" stop-color="#D6432C"/><stop offset="1" stop-color="#9D251E"/></radialGradient>
<radialGradient id="t2" cx="37%" cy="26%" r="80%"><stop offset="0" stop-color="#F78E5D"/><stop offset=".38" stop-color="#DF5537"/><stop offset="1" stop-color="#AE2A20"/></radialGradient>
<linearGradient id="leaf" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#7F904A"/><stop offset="1" stop-color="#40542B"/></linearGradient>
<radialGradient id="sh" cx="50%" cy="50%" r="50%"><stop stop-color="#2B1A12" stop-opacity=".28"/><stop offset="1" stop-color="#2B1A12" stop-opacity="0"/></radialGradient>
""", """
<ellipse cx="270" cy="424" rx="210" ry="38" fill="url(#sh)"/>
<!-- feuillage arrière -->
<path d="M265 165 C300 110 385 100 430 130 C400 137 384 157 397 180 C350 183 305 177 265 165Z" fill="url(#leaf)"/>
<path d="M270 168 C320 140 380 128 425 131" fill="none" stroke="#C8D095" stroke-width="3" opacity=".5"/>
<path d="M120 203 C79 180 66 133 86 96 C124 117 149 158 152 195Z" fill="url(#leaf)"/>
<!-- tomate arrière gauche -->
<g>
<path d="M93 310 C86 224 145 173 211 166 C277 159 344 197 351 292 C358 379 311 433 226 436 C146 438 99 393 93 310Z" fill="url(#t1)"/>
<path d="M131 267 C117 313 118 365 142 397" fill="none" stroke="#7F1B19" stroke-width="5" opacity=".28"/>
<path d="M197 180 C160 220 142 284 153 375" fill="none" stroke="#7F1B19" stroke-width="5" opacity=".18"/>
<path d="M236 167 C212 208 193 266 184 322" fill="none" stroke="#7F1B19" stroke-width="4" opacity=".16"/>
<ellipse cx="173" cy="241" rx="34" ry="15" transform="rotate(-28 173 241)" fill="#FFF2D8" opacity=".3"/>
<!-- calice -->
<path d="M220 167 L198 137 L235 148 L244 115 L256 148 L292 127 L272 158 L315 158 L278 172 L284 199 L254 177 L221 197 L235 172Z" fill="#4B6231"/>
<path d="M247 167 C245 123 250 95 259 70" fill="none" stroke="#576936" stroke-width="10" stroke-linecap="round"/>
</g>
<!-- tomate avant droite -->
<g>
<path d="M218 320 C213 258 257 218 311 216 C367 214 422 245 429 313 C435 381 395 420 329 426 C264 432 223 395 218 320Z" fill="url(#t2)"/>
<path d="M258 287 C247 323 249 362 267 385" fill="none" stroke="#8B241B" stroke-width="4" opacity=".24"/>
<path d="M309 225 C283 255 272 303 279 358" fill="none" stroke="#8B241B" stroke-width="4" opacity=".18"/>
<ellipse cx="280" cy="278" rx="27" ry="12" transform="rotate(-33 280 278)" fill="#FFE9CB" opacity=".35"/>
<path d="M320 222 L310 192 L335 203 L352 180 L356 208 L383 196 L368 220 L401 230 L362 235 L354 259 L338 236 L308 247 L319 229Z" fill="#5A7139"/>
<path d="M322 225 C334 194 367 173 401 166" fill="none" stroke="#4B6231" stroke-width="8" stroke-linecap="round"/>
<path d="M398 167 C427 154 457 157 480 174 C456 185 424 182 398 167Z" fill="url(#leaf)"/>
</g>
<!-- moucheter naturel -->
<g fill="#FFF1DC" opacity=".35"><circle cx="148" cy="369" r="2"/><circle cx="169" cy="388" r="1.3"/><circle cx="356" cy="354" r="1.5"/><circle cx="379" cy="383" r="2"/></g>
""")

# ---------------------------------------------------------------------------
# OIGNON
# ---------------------------------------------------------------------------
svg("oignon", """
<radialGradient id="o1" cx="36%" cy="28%" r="85%"><stop stop-color="#F4D391"/><stop offset=".5" stop-color="#D4984F"/><stop offset="1" stop-color="#9B5A2A"/></radialGradient>
<radialGradient id="o2" cx="35%" cy="26%" r="85%"><stop stop-color="#FBE3AC"/><stop offset=".48" stop-color="#DBA85F"/><stop offset="1" stop-color="#AA6B37"/></radialGradient>
<radialGradient id="o3" cx="36%" cy="24%" r="86%"><stop stop-color="#F5DCBF"/><stop offset=".48" stop-color="#C98C68"/><stop offset="1" stop-color="#8A4E43"/></radialGradient>
<linearGradient id="l3" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#8B9A57"/><stop offset="1" stop-color="#536438"/></linearGradient>
<radialGradient id="sh" cx="50%" cy="50%" r="50%"><stop stop-color="#2B1A12" stop-opacity=".26"/><stop offset="1" stop-color="#2B1A12" stop-opacity="0"/></radialGradient>
""", """
<ellipse cx="259" cy="428" rx="205" ry="34" fill="url(#sh)"/>
<!-- pousses -->
<path d="M280 158 C266 107 287 61 329 39 C319 85 327 112 302 162Z" fill="url(#l3)"/>
<path d="M277 154 C296 111 311 79 331 43" fill="none" stroke="#D4D8A0" stroke-width="3" opacity=".55"/>
<path d="M270 157 C232 121 211 99 183 91 C204 124 230 145 257 166Z" fill="url(#l3)"/>
<!-- oignon arrière droit rosé -->
<path d="M284 159 C324 173 360 214 365 270 C370 333 355 372 325 386 C300 397 273 378 266 327 C258 268 258 201 284 159Z" fill="url(#o3)"/>
<path d="M293 175 C327 199 342 248 348 318" fill="none" stroke="#7B3F3E" stroke-width="3.5" opacity=".28"/>
<path d="M281 171 C262 211 265 280 272 339" fill="none" stroke="#7B3F3E" stroke-width="3" opacity=".25"/>
<ellipse cx="320" cy="244" rx="14" ry="33" transform="rotate(28 320 244)" fill="#FFF0DA" opacity=".25"/>
<!-- oignon principal doré -->
<path d="M251 155 C304 172 350 224 352 295 C354 355 324 390 273 395 C220 400 175 358 173 292 C171 229 202 175 251 155Z" fill="url(#o1)"/>
<path d="M243 167 C215 205 203 264 207 339" fill="none" stroke="#8F5126" stroke-width="3.5" opacity=".3"/>
<path d="M250 161 C239 214 241 299 252 386" fill="none" stroke="#8F5126" stroke-width="3" opacity=".28"/>
<path d="M259 162 C290 213 300 282 292 385" fill="none" stroke="#8F5126" stroke-width="3" opacity=".27"/>
<path d="M279 170 C327 212 337 280 323 359" fill="none" stroke="#8F5126" stroke-width="3" opacity=".22"/>
<path d="M219 370 C238 380 280 384 303 372 M243 387 C264 391 284 389 298 384" fill="none" stroke="#6E3E22" stroke-width="2" opacity=".35"/>
<ellipse cx="269" cy="236" rx="31" ry="17" transform="rotate(72 269 236)" fill="#FFE7AF" opacity=".27"/>
<!-- oignon gauche clair -->
<path d="M174 248 C146 218 85 225 70 287 C54 350 91 389 137 390 C183 390 201 347 194 297 C190 273 184 258 174 248Z" fill="url(#o2)"/>
<path d="M157 266 C128 268 105 295 102 342 C101 358 104 370 111 380" fill="none" stroke="#A46A36" stroke-width="3" opacity=".33"/>
<path d="M164 256 C150 305 150 349 161 382" fill="none" stroke="#A46A36" stroke-width="3" opacity=".28"/>
<path d="M112 374 C130 382 153 382 170 376" fill="none" stroke="#7F4B24" stroke-width="2" opacity=".35"/>
<path d="M158 250 C170 230 181 221 190 214 M164 252 C181 236 193 229 202 226" fill="none" stroke="#6D5734" stroke-width="5" stroke-linecap="round"/>
<!-- racines -->
<g fill="none" stroke="#805634" stroke-width="2" opacity=".8"><path d="M270 394 C268 405 275 413 271 422"/><path d="M278 394 C282 403 289 406 291 413"/><path d="M135 390 C133 399 138 405 135 411"/><path d="M143 390 C146 398 150 400 152 405"/><path d="M322 386 C319 395 323 402 320 408"/></g>
""")

# ---------------------------------------------------------------------------
# PIMENT
# ---------------------------------------------------------------------------
svg("piment", """
<linearGradient id="pg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#98AD5E"/><stop offset=".45" stop-color="#667D3B"/><stop offset="1" stop-color="#354C28"/></linearGradient>
<linearGradient id="pr" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#F07C59"/><stop offset=".45" stop-color="#D63E2E"/><stop offset="1" stop-color="#8C211A"/></linearGradient>
<linearGradient id="leaf" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#7C9149"/><stop offset="1" stop-color="#3A502D"/></linearGradient>
<radialGradient id="sh" cx="50%" cy="50%" r="50%"><stop stop-color="#2B1A12" stop-opacity=".25"/><stop offset="1" stop-color="#2B1A12" stop-opacity="0"/></radialGradient>
""", """
<ellipse cx="260" cy="426" rx="205" ry="36" fill="url(#sh)"/>
<!-- feuillage -->
<g fill="url(#leaf)">
<path d="M253 142 C232 91 184 69 132 79 C159 122 199 149 251 152Z"/>
<path d="M262 141 C296 87 354 76 410 102 C379 142 331 158 260 151Z"/>
<path d="M253 149 C211 145 166 174 141 226 C194 223 238 198 261 158Z"/>
</g>
<g fill="none" stroke="#C5D195" stroke-width="2.5" opacity=".55"><path d="M241 147 C207 122 170 99 137 82"/><path d="M275 143 C315 112 354 100 401 103"/><path d="M248 160 C213 177 178 200 148 222"/></g>
<!-- tige centrale -->
<path d="M258 103 C252 173 254 236 263 305" fill="none" stroke="#445934" stroke-width="11" stroke-linecap="round"/>
<path d="M257 108 C252 170 254 236 263 302" fill="none" stroke="#99AC69" stroke-width="3" stroke-linecap="round" opacity=".6"/>
<!-- piment vert courbé gauche -->
<g>
<path d="M250 201 C208 213 160 251 146 297 C131 346 146 389 190 421 C193 386 214 361 240 336 C277 300 299 257 288 213 C282 197 267 196 250 201Z" fill="url(#pg)"/>
<path d="M258 211 C230 236 192 270 174 315 C164 342 164 367 174 390" fill="none" stroke="#B9CA7B" stroke-width="8" stroke-linecap="round" opacity=".42"/>
<path d="M266 207 C266 227 263 244 254 264" fill="none" stroke="#2F4728" stroke-width="4" opacity=".35"/>
<path d="M251 199 C249 183 256 168 267 158 C276 179 278 191 277 204 C267 206 259 204 251 199Z" fill="#405932"/>
</g>
<!-- piment vert à droite -->
<g>
<path d="M265 200 C318 197 366 221 389 263 C416 312 415 358 396 409 C357 377 336 346 320 306 C300 258 272 230 265 200Z" fill="url(#pg)"/>
<path d="M279 209 C317 225 354 256 370 295 C384 331 388 356 393 382" fill="none" stroke="#B9CA7B" stroke-width="7" stroke-linecap="round" opacity=".38"/>
<path d="M267 199 C268 184 273 170 281 158 C293 175 298 189 297 202 C287 206 275 204 267 199Z" fill="#405932"/>
</g>
<!-- piment rouge central -->
<g>
<path d="M257 180 C235 224 226 273 231 323 C235 369 252 412 277 447 C268 402 291 369 313 334 C343 288 345 238 316 198 C299 180 274 177 257 180Z" fill="url(#pr)"/>
<path d="M268 192 C260 237 255 283 256 323 C256 357 262 382 271 407" fill="none" stroke="#FFB08B" stroke-width="10" stroke-linecap="round" opacity=".38"/>
<path d="M262 191 C266 207 271 217 279 228" fill="none" stroke="#751A15" stroke-width="4" opacity=".35"/>
<path d="M252 183 C253 166 258 152 269 141 C279 160 280 177 279 190 C270 194 260 191 252 183Z" fill="#445D33"/>
</g>
<!-- petits accents -->
<g fill="#FFF7E9" opacity=".55"><circle cx="167" cy="334" r="3"/><circle cx="345" cy="290" r="2.5"/><circle cx="317" cy="347" r="2"/></g>
""")

# ---------------------------------------------------------------------------
# AUBERGINE
# ---------------------------------------------------------------------------
svg("aubergine", """
<radialGradient id="au1" cx="33%" cy="25%" r="88%"><stop stop-color="#A968B1"/><stop offset=".27" stop-color="#6C357D"/><stop offset=".68" stop-color="#3C1D4D"/><stop offset="1" stop-color="#1F132D"/></radialGradient>
<radialGradient id="au2" cx="35%" cy="25%" r="88%"><stop stop-color="#C185C2"/><stop offset=".26" stop-color="#874993"/><stop offset=".7" stop-color="#4B245E"/><stop offset="1" stop-color="#2A1936"/></radialGradient>
<linearGradient id="cal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#8B9B53"/><stop offset="1" stop-color="#43552F"/></linearGradient>
<radialGradient id="sh" cx="50%" cy="50%" r="50%"><stop stop-color="#2B1A12" stop-opacity=".27"/><stop offset="1" stop-color="#2B1A12" stop-opacity="0"/></radialGradient>
""", """
<ellipse cx="262" cy="437" rx="204" ry="34" fill="url(#sh)"/>
<!-- feuilles et tige -->
<path d="M391 211 C414 166 452 149 479 149 C466 183 438 208 400 220Z" fill="url(#cal)"/>
<path d="M397 213 C432 191 453 174 471 155" fill="none" stroke="#CBD39C" stroke-width="2.5" opacity=".55"/>
<path d="M324 163 C276 114 214 119 163 150 C211 180 268 188 326 178Z" fill="url(#cal)"/>
<path d="M318 170 C279 153 236 143 187 149" fill="none" stroke="#C4D197" stroke-width="2.5" opacity=".55"/>
<!-- grande aubergine arrière, en diagonale -->
<g transform="rotate(28 310 290)">
<path d="M332 177 C373 194 377 268 350 339 C326 402 264 453 213 440 C175 430 173 380 203 327 C232 276 281 230 300 184 C307 169 319 170 332 177Z" fill="url(#au1)"/>
<path d="M312 215 C278 252 238 304 207 371" fill="none" stroke="#D5A7DC" stroke-width="12" stroke-linecap="round" opacity=".27"/>
<path d="M282 232 C255 275 229 324 214 377" fill="none" stroke="#D5A7DC" stroke-width="5" stroke-linecap="round" opacity=".16"/>
<path d="M320 182 C334 176 351 176 364 181 C352 200 340 213 321 219 C311 207 310 194 320 182Z" fill="url(#cal)"/>
<path d="M331 176 C333 155 343 137 356 122" fill="none" stroke="#4D6238" stroke-width="13" stroke-linecap="round"/>
<path d="M332 176 C333 157 341 139 352 127" fill="none" stroke="#AAB879" stroke-width="3" stroke-linecap="round" opacity=".55"/>
</g>
<!-- aubergine avant -->
<g transform="rotate(-32 236 315)">
<path d="M248 186 C288 187 315 229 308 287 C302 346 263 411 205 436 C163 453 124 431 131 388 C139 342 180 287 205 228 C215 205 227 186 248 186Z" fill="url(#au2)"/>
<path d="M233 219 C216 263 183 321 164 381" fill="none" stroke="#F0C6EE" stroke-width="11" stroke-linecap="round" opacity=".3"/>
<path d="M247 189 C225 186 208 201 202 220 C224 225 248 218 262 204 C262 195 255 190 247 189Z" fill="url(#cal)"/>
<path d="M226 197 C218 180 208 167 193 155" fill="none" stroke="#4D6238" stroke-width="13" stroke-linecap="round"/>
<path d="M229 195 C220 179 212 168 199 158" fill="none" stroke="#AAB879" stroke-width="3" stroke-linecap="round" opacity=".5"/>
<ellipse cx="236" cy="248" rx="9" ry="24" transform="rotate(-39 236 248)" fill="#FFF2FD" opacity=".22"/>
</g>
<g fill="#F2D8F2" opacity=".34"><circle cx="184" cy="328" r="2"/><circle cx="203" cy="359" r="1.3"/><circle cx="298" cy="365" r="1.5"/></g>
""")

# ---------------------------------------------------------------------------
# GOMBO
# ---------------------------------------------------------------------------
svg("gombo", """
<linearGradient id="go1" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#A7BB6B"/><stop offset=".45" stop-color="#6F8B47"/><stop offset="1" stop-color="#3B5631"/></linearGradient>
<linearGradient id="go2" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#C4D186"/><stop offset=".5" stop-color="#819D54"/><stop offset="1" stop-color="#48653A"/></linearGradient>
<radialGradient id="cut" cx="42%" cy="40%" r="65%"><stop stop-color="#F4EDC6"/><stop offset=".7" stop-color="#D8D49A"/><stop offset="1" stop-color="#83985A"/></radialGradient>
<radialGradient id="seed" cx="40%" cy="35%" r="70%"><stop stop-color="#FFF8E3"/><stop offset="1" stop-color="#C6BA8A"/></radialGradient>
<radialGradient id="sh" cx="50%" cy="50%" r="50%"><stop stop-color="#2B1A12" stop-opacity=".25"/><stop offset="1" stop-color="#2B1A12" stop-opacity="0"/></radialGradient>
""", """
<ellipse cx="260" cy="432" rx="206" ry="34" fill="url(#sh)"/>
<!-- grande feuille lobée -->
<path d="M280 129 C317 75 382 69 430 103 C420 120 405 127 408 145 C382 146 373 171 349 171 C327 197 282 178 271 148Z" fill="url(#go2)"/>
<g fill="none" stroke="#DFE7B4" stroke-width="2.4" opacity=".6"><path d="M282 145 C325 116 370 102 419 106"/><path d="M323 119 C329 103 331 92 333 82"/><path d="M352 111 C362 128 376 138 398 140"/></g>
<!-- trois gombos en éventail -->
<g transform="rotate(-38 268 290)">
<path d="M249 123 C226 191 225 288 239 377 C245 415 252 443 260 462 C270 426 279 383 281 342 C285 262 276 189 264 127 C260 112 254 112 249 123Z" fill="url(#go1)"/>
<path d="M253 138 C245 226 248 346 260 444" fill="none" stroke="#D4DD9A" stroke-width="4" opacity=".55"/><path d="M270 146 C278 238 274 337 265 414" fill="none" stroke="#29462C" stroke-width="4" opacity=".23"/><path d="M257 126 C253 112 249 101 244 91 C252 96 260 105 265 122Z" fill="#465D34"/>
</g>
<g transform="rotate(8 264 287)">
<path d="M250 129 C225 200 220 294 232 381 C238 419 243 444 251 460 C264 424 275 378 276 335 C276 253 275 184 267 131 C264 114 255 115 250 129Z" fill="url(#go2)"/>
<path d="M253 145 C240 234 238 342 249 438" fill="none" stroke="#E2E8B4" stroke-width="3.5" opacity=".55"/><path d="M268 150 C280 238 269 342 258 413" fill="none" stroke="#29462C" stroke-width="4" opacity=".25"/><path d="M257 132 C254 114 250 103 245 92 C252 96 263 108 271 127Z" fill="#465D34"/>
</g>
<g transform="rotate(49 267 280)">
<path d="M249 127 C228 194 227 280 240 365 C246 400 253 426 261 444 C273 409 282 364 282 325 C283 250 273 182 264 129 C259 113 253 113 249 127Z" fill="url(#go1)"/>
<path d="M252 140 C244 225 247 334 259 427" fill="none" stroke="#D4DD9A" stroke-width="4" opacity=".5"/><path d="M269 147 C279 229 273 326 264 399" fill="none" stroke="#29462C" stroke-width="4" opacity=".25"/><path d="M255 129 C253 111 248 100 243 90 C251 95 260 105 268 124Z" fill="#465D34"/>
</g>
<!-- coupe en étoile -->
<g>
<circle cx="350" cy="368" r="72" fill="#4B6638"/>
<circle cx="350" cy="368" r="63" fill="url(#cut)"/>
<g fill="url(#seed)" stroke="#AEA276" stroke-width="2">
<path d="M350 332 C364 344 364 356 350 366 C337 356 337 344 350 332Z"/>
<path d="M350 404 C337 393 337 380 350 370 C364 381 364 393 350 404Z"/>
<path d="M314 368 C326 355 339 355 350 368 C338 382 326 382 314 368Z"/>
<path d="M386 368 C374 382 362 382 350 368 C362 355 374 355 386 368Z"/>
<path d="M325 344 C337 339 349 345 352 360 C338 366 326 358 325 344Z"/>
<path d="M375 392 C362 398 351 393 348 377 C361 372 374 380 375 392Z"/>
<path d="M375 344 C366 356 357 361 350 360 C351 346 363 339 375 344Z"/>
<path d="M326 393 C325 380 335 372 348 376 C349 391 337 398 326 393Z"/>
</g>
<circle cx="350" cy="368" r="12" fill="#EFE8C0"/>
<path d="M305 330 C322 303 352 293 381 303" fill="none" stroke="#FFF7DF" stroke-width="5" stroke-linecap="round" opacity=".35"/>
</g>
<g fill="#E8EFBF" opacity=".4"><circle cx="176" cy="316" r="2"/><circle cx="156" cy="366" r="2.4"/><circle cx="392" cy="286" r="1.6"/></g>
""")

# ---------------------------------------------------------------------------
# PAPAYE
# ---------------------------------------------------------------------------
svg("papaye", """
<radialGradient id="pwhole" cx="34%" cy="26%" r="86%"><stop stop-color="#C8D883"/><stop offset=".36" stop-color="#8BA552"/><stop offset=".76" stop-color="#5B773B"/><stop offset="1" stop-color="#3B522D"/></radialGradient>
<linearGradient id="flesh" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#FFC45D"/><stop offset=".5" stop-color="#F58B38"/><stop offset="1" stop-color="#DE5C2F"/></linearGradient>
<radialGradient id="cav" cx="50%" cy="48%" r="55%"><stop stop-color="#B3442D"/><stop offset=".5" stop-color="#D45E39"/><stop offset="1" stop-color="#EC8A3F"/></radialGradient>
<radialGradient id="seed" cx="36%" cy="30%" r="70%"><stop stop-color="#81756C"/><stop offset=".45" stop-color="#352F31"/><stop offset="1" stop-color="#171417"/></radialGradient>
<radialGradient id="sh" cx="50%" cy="50%" r="50%"><stop stop-color="#2B1A12" stop-opacity=".28"/><stop offset="1" stop-color="#2B1A12" stop-opacity="0"/></radialGradient>
""", """
<ellipse cx="260" cy="432" rx="208" ry="36" fill="url(#sh)"/>
<!-- feuille -->
<path d="M146 152 C99 122 65 82 68 42 C112 55 153 90 172 143Z" fill="#6D8449"/>
<path d="M155 146 C128 112 101 79 73 49" fill="none" stroke="#D0DBA3" stroke-width="3" opacity=".65"/>
<path d="M164 151 C144 104 151 56 186 21 C216 59 218 104 185 151Z" fill="#7B9250"/>
<path d="M177 151 C173 111 180 70 190 33" fill="none" stroke="#D0DBA3" stroke-width="3" opacity=".6"/>
<!-- fruit entier debout -->
<g transform="rotate(9 335 245)">
<path d="M330 98 C370 106 386 164 393 228 C401 292 398 349 376 381 C355 413 314 410 291 378 C266 342 258 284 274 213 C288 152 300 98 330 98Z" fill="url(#pwhole)"/>
<path d="M328 109 C346 139 355 191 352 254 C349 307 334 353 315 394" fill="none" stroke="#DDE6AA" stroke-width="8" stroke-linecap="round" opacity=".26"/>
<path d="M303 164 C286 213 282 274 289 329" fill="none" stroke="#344B2A" stroke-width="4" opacity=".28"/>
<path d="M365 160 C386 219 388 284 373 342" fill="none" stroke="#344B2A" stroke-width="4" opacity=".24"/>
<path d="M328 98 C327 85 331 73 340 63" fill="none" stroke="#4B5E34" stroke-width="9" stroke-linecap="round"/>
<ellipse cx="308" cy="237" rx="12" ry="45" transform="rotate(-5 308 237)" fill="#FFF5C9" opacity=".2"/>
</g>
<!-- moitié avant -->
<g transform="rotate(-17 250 305)">
<path d="M248 178 C289 167 316 217 316 290 C317 354 309 419 276 448 C250 471 218 456 197 417 C166 360 167 267 195 211 C207 187 226 183 248 178Z" fill="#6E8B43"/>
<path d="M247 193 C281 186 298 231 298 294 C299 349 290 408 266 432 C247 450 226 437 209 402 C183 351 183 271 208 220 C219 200 232 196 247 193Z" fill="url(#flesh)"/>
<path d="M244 224 C251 272 248 343 237 406 C223 369 211 326 212 284 C213 252 223 228 244 224Z" fill="url(#cav)"/>
<g fill="url(#seed)">
<circle cx="230" cy="248" r="8"/><circle cx="246" cy="263" r="9"/><circle cx="226" cy="275" r="9"/><circle cx="242" cy="291" r="10"/><circle cx="223" cy="303" r="9"/><circle cx="239" cy="320" r="10"/><circle cx="225" cy="334" r="9"/><circle cx="238" cy="351" r="9"/><circle cx="228" cy="367" r="8"/><circle cx="237" cy="384" r="7"/><circle cx="242" cy="278" r="7"/><circle cx="234" cy="314" r="6"/>
</g>
<path d="M255 215 C282 219 283 287 279 332" fill="none" stroke="#FFE3A5" stroke-width="5" stroke-linecap="round" opacity=".45"/>
<g fill="#FFF1BF" opacity=".45"><circle cx="267" cy="396" r="2.5"/><circle cx="258" cy="248" r="2"/><circle cx="271" cy="305" r="2"/></g>
</g>
""")

# ---------------------------------------------------------------------------
# MANGUE
# ---------------------------------------------------------------------------
svg("mangue", """
<radialGradient id="mg" cx="33%" cy="25%" r="88%"><stop stop-color="#FFCC64"/><stop offset=".34" stop-color="#F6A340"/><stop offset=".66" stop-color="#E56B42"/><stop offset="1" stop-color="#B63834"/></radialGradient>
<linearGradient id="mg2" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#FFDB78"/><stop offset=".48" stop-color="#F5AA45"/><stop offset="1" stop-color="#E36A3F"/></linearGradient>
<linearGradient id="cube" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#FFE17F"/><stop offset="1" stop-color="#F39936"/></linearGradient>
<radialGradient id="sh" cx="50%" cy="50%" r="50%"><stop stop-color="#2B1A12" stop-opacity=".28"/><stop offset="1" stop-color="#2B1A12" stop-opacity="0"/></radialGradient>
""", """
<ellipse cx="260" cy="435" rx="207" ry="35" fill="url(#sh)"/>
<!-- feuilles -->
<path d="M340 146 C369 91 429 69 476 82 C460 124 415 158 352 160Z" fill="#5F7840"/>
<path d="M350 152 C391 118 432 98 463 87" fill="none" stroke="#D1DBA3" stroke-width="3" opacity=".65"/>
<path d="M334 151 C320 108 328 65 360 38 C386 73 386 118 357 158Z" fill="#72884A"/>
<path d="M343 151 C344 110 349 76 359 48" fill="none" stroke="#D1DBA3" stroke-width="2.7" opacity=".55"/>
<!-- mangue entière -->
<g transform="rotate(-15 246 287)">
<path d="M238 137 C297 126 351 172 368 238 C386 307 357 375 295 398 C232 421 165 390 143 329 C123 273 143 203 184 164 C200 148 217 141 238 137Z" fill="url(#mg)"/>
<path d="M203 173 C167 212 151 271 164 322 C171 351 187 372 212 383" fill="none" stroke="#FFE3A1" stroke-width="11" stroke-linecap="round" opacity=".30"/>
<path d="M280 158 C311 192 330 242 327 293" fill="none" stroke="#B8332F" stroke-width="4" opacity=".18"/>
<path d="M230 139 C235 119 250 104 269 95" fill="none" stroke="#53663A" stroke-width="12" stroke-linecap="round"/>
<g fill="#FFE6AB" opacity=".55"><circle cx="300" cy="327" r="2.3"/><circle cx="180" cy="295" r="1.8"/><circle cx="246" cy="230" r="1.7"/></g>
</g>
<!-- mangue découpée en hérisson -->
<g transform="rotate(19 352 324)">
<path d="M302 235 C323 196 381 191 416 221 C451 252 455 313 429 357 C404 399 353 421 312 403 C279 388 277 344 284 302 C288 278 293 255 302 235Z" fill="#6E8944"/>
<path d="M311 241 C330 211 375 211 403 238 C432 266 435 316 412 351 C391 385 350 401 319 388 C293 376 288 343 294 306 C298 283 302 260 311 241Z" fill="url(#mg2)"/>
<!-- cubes surélevés -->
<g stroke="#B6602D" stroke-width="5" stroke-linejoin="round">
<rect x="310" y="246" width="46" height="43" rx="7" fill="url(#cube)" transform="rotate(-11 333 267)"/>
<rect x="359" y="245" width="46" height="43" rx="7" fill="url(#cube)" transform="rotate(8 382 267)"/>
<rect x="298" y="297" width="48" height="44" rx="7" fill="url(#cube)" transform="rotate(-3 322 319)"/>
<rect x="354" y="298" width="48" height="44" rx="7" fill="url(#cube)" transform="rotate(11 378 320)"/>
<rect x="310" y="349" width="48" height="43" rx="7" fill="url(#cube)" transform="rotate(-2 334 371)"/>
<rect x="365" y="351" width="46" height="42" rx="7" fill="url(#cube)" transform="rotate(14 388 372)"/>
</g>
<g fill="#FFE99D" opacity=".65"><path d="M318 253 L347 248" stroke="#FFE99D" stroke-width="4" stroke-linecap="round"/><path d="M307 304 L334 301" stroke="#FFE99D" stroke-width="4" stroke-linecap="round"/><path d="M364 254 L390 259" stroke="#FFE99D" stroke-width="4" stroke-linecap="round"/><path d="M375 359 L395 365" stroke="#FFE99D" stroke-width="4" stroke-linecap="round"/></g>
</g>
<!-- mouchetures -->
<g fill="#FFF4D3" opacity=".36"><circle cx="151" cy="327" r="2"/><circle cx="169" cy="264" r="1.5"/><circle cx="234" cy="383" r="1.7"/></g>
""")

# ---------------------------------------------------------------------------
# CITRON (citron vert)
# ---------------------------------------------------------------------------
svg("citron", """
<radialGradient id="li" cx="34%" cy="27%" r="88%"><stop stop-color="#DDE28D"/><stop offset=".42" stop-color="#9DB34E"/><stop offset=".78" stop-color="#628036"/><stop offset="1" stop-color="#3D5929"/></radialGradient>
<radialGradient id="cutrind" cx="38%" cy="35%" r="75%"><stop stop-color="#BCD16C"/><stop offset="1" stop-color="#5B7A32"/></radialGradient>
<radialGradient id="pulp" cx="42%" cy="35%" r="68%"><stop stop-color="#F0E99A"/><stop offset=".52" stop-color="#D8D563"/><stop offset="1" stop-color="#AABA45"/></radialGradient>
<radialGradient id="sh" cx="50%" cy="50%" r="50%"><stop stop-color="#2B1A12" stop-opacity=".26"/><stop offset="1" stop-color="#2B1A12" stop-opacity="0"/></radialGradient>
""", """
<ellipse cx="260" cy="431" rx="208" ry="35" fill="url(#sh)"/>
<!-- feuilles -->
<path d="M322 155 C356 98 423 76 482 93 C455 137 404 166 338 167Z" fill="#5F7A3D"/>
<path d="M332 160 C377 131 421 111 465 97" fill="none" stroke="#D4DEA5" stroke-width="3" opacity=".65"/>
<path d="M320 154 C302 106 312 61 344 34 C374 72 377 119 346 163Z" fill="#7D9350"/>
<path d="M335 157 C332 115 334 81 344 46" fill="none" stroke="#D4DEA5" stroke-width="2.8" opacity=".55"/>
<!-- citron entier -->
<g transform="rotate(-17 230 269)">
<path d="M228 134 C281 126 343 156 369 218 C396 283 380 357 324 392 C277 420 207 404 168 357 C131 312 127 244 162 190 C179 162 201 141 228 134Z" fill="url(#li)"/>
<path d="M222 141 C207 129 187 127 174 140 C181 154 195 163 211 161Z" fill="#7A9241"/>
<path d="M199 171 C164 215 154 279 174 326 C190 364 218 386 254 394" fill="none" stroke="#E2EAAC" stroke-width="9" stroke-linecap="round" opacity=".32"/>
<g fill="#F8F5C7" opacity=".32"><circle cx="272" cy="208" r="2"/><circle cx="308" cy="270" r="1.8"/><circle cx="228" cy="308" r="1.6"/><circle cx="298" cy="349" r="2.2"/><circle cx="249" cy="184" r="1.4"/><circle cx="335" cy="222" r="1.5"/><circle cx="184" cy="250" r="1.7"/></g>
</g>
<!-- citron coupé -->
<g transform="rotate(14 355 366)">
<circle cx="355" cy="366" r="94" fill="#365325"/>
<circle cx="355" cy="366" r="86" fill="url(#cutrind)"/>
<circle cx="355" cy="366" r="76" fill="#F3F0C5"/>
<circle cx="355" cy="366" r="70" fill="url(#pulp)"/>
<!-- quartiers -->
<g stroke="#F3F0C5" stroke-width="8" stroke-linecap="round">
<path d="M355 296 L355 436"/><path d="M285 366 L425 366"/><path d="M305 316 L405 416"/><path d="M405 316 L305 416"/>
</g>
<g fill="#FFF7C9" opacity=".3">
<path d="M362 310 C379 316 393 329 399 345 C382 342 367 333 359 321Z"/><path d="M403 365 C401 384 390 399 374 407 C377 388 385 374 398 363Z"/><path d="M357 422 C339 419 322 407 315 390 C333 392 349 403 357 414Z"/><path d="M308 369 C307 351 320 331 336 324 C334 344 325 361 312 371Z"/>
</g>
<circle cx="355" cy="366" r="9" fill="#F3F0C5"/>
<path d="M307 334 C325 311 350 299 377 301" fill="none" stroke="#FFFCDF" stroke-width="4" stroke-linecap="round" opacity=".42"/>
</g>
<g fill="#C3D184" opacity=".42"><circle cx="141" cy="337" r="2.5"/><circle cx="272" cy="421" r="9"/><circle cx="295" cy="405" r="3.2"/></g>
""")

print("Illustrations SVG :", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))))
