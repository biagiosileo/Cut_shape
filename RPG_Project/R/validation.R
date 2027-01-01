# Validazione: restituisce tutti i problemi trovati, non solo il primo.

bad_ids <- function(df, what) {
  c(if (anyNA(df$id)) paste0(what, ": id mancante"),
    if (anyDuplicated(df$id)) paste0(what, ": id duplicati"))
}

validate_creatures <- function(src, sprites_dir = NULL) {
  d <- src$creatures
  p <- bad_ids(d, "creature")
  need <- c("id", "name", "type1", "hp", "attack", "defense", "speed",
            "base_exp", "catch_rate", "sprite", "learnset")
  miss <- setdiff(need, names(d))
  if (length(miss)) return(c(p, paste("creature: colonne mancanti:", paste(miss, collapse = ", "))))
  for (i in seq_len(nrow(d))) {
    say <- function(...) p <<- c(p, paste0("creatura ", d$id[i], ": ", ...))
    if (is.na(d$name[i]) || !nzchar(d$name[i])) say("nome mancante")
    if (!d$type1[i] %in% names(src$rules$types)) say("tipo sconosciuto ", d$type1[i])
    for (s in c("hp", "attack", "defense", "speed")) {
      v <- d[[s]][i]
      if (!is.numeric(v) || is.na(v) || v < 1 || v > 255) say(s, " fuori da 1-255")
    }
    cr <- d$catch_rate[i]
    if (is.na(cr) || cr <= 0 || cr > 1) say("catch_rate fuori da 0-1")
    ls <- tryCatch(parse_learnset(d$learnset[i]), error = function(e) NULL)
    if (is.null(ls)) say("learnset non valido") else {
      bad <- setdiff(ls$move_id, src$moves$id)
      if (length(bad)) say("mosse inesistenti: ", paste(bad, collapse = ", "))
      if (!any(ls$level <= 1)) say("nessuna mossa al livello 1")
    }
    if (!is.null(sprites_dir) && !file.exists(file.path(sprites_dir, paste0(d$sprite[i], ".png"))))
      say("sprite mancante: ", d$sprite[i])
  }
  p
}

validate_moves <- function(src) {
  d <- src$moves
  p <- bad_ids(d, "mosse")
  for (i in seq_len(nrow(d))) {
    say <- function(...) p <<- c(p, paste0("mossa ", d$id[i], ": ", ...))
    if (!d$type[i] %in% names(src$rules$types)) say("tipo sconosciuto ", d$type[i])
    if (is.na(d$power[i]) || d$power[i] < 0 || d$power[i] > 250) say("potenza fuori da 0-250")
    if (is.na(d$accuracy[i]) || d$accuracy[i] < 1 || d$accuracy[i] > 100) say("precisione fuori da 1-100")
    if (is.na(d$pp[i]) || d$pp[i] < 1) say("PP non validi")
    if (!d$effect[i] %in% c("", "burn", "heal", "attack_down")) say("effetto sconosciuto ", d$effect[i])
    if (d$power[i] %in% 0 && d$effect[i] == "") say("senza danno e senza effetto")
  }
  p
}

validate_map <- function(map, src, sprites_dir = NULL) {
  p <- character()
  say <- function(...) p <<- c(p, paste0("mappa ", map$id, ": ", ...))
  w <- unique(nchar(unlist(map$rows)))
  if (length(w) != 1 || w < 1) { say("righe di lunghezza diversa"); return(p) }
  h <- length(map$rows)
  unknown <- setdiff(unique(c(map_chars(map))), src$tiles$char)
  if (length(unknown)) { say("tile sconosciuti: ", paste(unknown, collapse = " ")); return(p) }

  solid <- function(m, x, y) {
    # Una mappa di arrivo malformata viene già segnalata per conto suo.
    if (length(unique(nchar(unlist(m$rows)))) != 1) return(FALSE)
    g <- map_ground(m, src$tiles)
    if (x < 0 || y < 0 || y >= nrow(g) || x >= ncol(g)) return(TRUE)
    src$tiles$solid[match(g[y + 1, x + 1], src$tiles$id)] == 1
  }
  occupied <- function(m, x, y) any(vapply(m$objects, function(o)
    o$type %in% blocking_types && is.null(o$when) && o$x == x && o$y == y, NA))

  if (solid(map, map$spawn$x, map$spawn$y) || occupied(map, map$spawn$x, map$spawn$y)) {
    say("lo spawn non è su una cella libera"); return(p)
  }
  ids <- vapply(map$objects, `[[`, "", "id")
  if (anyDuplicated(ids)) say("oggetti con id duplicato")
  seen <- reachable_cells(map, src$tiles)
  near <- function(x, y) {
    ys <- c(y, y - 1, y + 1, y, y) + 1; xs <- c(x, x, x, x - 1, x + 1) + 1
    ok <- ys >= 1 & xs >= 1 & ys <= h & xs <= w
    any(seen[cbind(ys[ok], xs[ok])])
  }
  for (o in map$objects) {
    tag <- paste0("oggetto ", o$id, ": ")
    if (!o$type %in% c("npc", "prop", "item", "warp", "trigger")) { say(tag, "tipo sconosciuto"); next }
    if (o$x < 0 || o$y < 0 || o$x >= w || o$y >= h) { say(tag, "fuori mappa"); next }
    if (!near(o$x, o$y)) say(tag, "irraggiungibile dallo spawn")
    if (o$type == "item" && !o$item %in% src$items$id) say(tag, "oggetto inesistente ", o$item)
    for (e in o$events) if (!e$run %in% names(src$dialogues)) say(tag, "dialogo inesistente ", e$run)
    if (o$type == "npc" && !length(o$events)) say(tag, "NPC senza eventi")
    if (!is.null(sprites_dir) && !is.null(o$sprite) &&
        !file.exists(file.path(sprites_dir, paste0(o$sprite, ".png")))) say(tag, "sprite mancante ", o$sprite)
    if (o$type == "warp") {
      dest <- src$maps[[o$to$map]]
      if (is.null(dest)) say(tag, "porta verso mappa inesistente ", o$to$map)
      else if (solid(dest, o$to$x, o$to$y) || occupied(dest, o$to$x, o$to$y)) say(tag, "arrivo su cella occupata")
    }
  }
  enc <- map$encounters
  if (!is.null(enc)) {
    if (enc$rate < 0 || enc$rate > 1) say("frequenza incontri fuori da 0-1")
    for (t in enc$table) {
      if (!t$creature_id %in% src$creatures$id) say("incontro con creatura inesistente ", t$creature_id)
      if (t$min < 1 || t$max < t$min || t$max > src$rules$max_level) say("livelli incontro non validi")
    }
  }
  p
}

validate_story <- function(src) {
  p <- character(); say <- function(...) p <<- c(p, paste0(...))
  trainers <- vapply(src$trainers, `[[`, "", "id")
  known <- c("who", "say", "set", "give", "take", "n", "choose_starter", "level", "battle", "heal", "step", "ending")
  set_flags <- character()
  for (id in names(src$dialogues)) for (s in src$dialogues[[id]]) {
    extra <- setdiff(names(s), known)
    if (length(extra)) say("dialogo ", id, ": comando sconosciuto ", paste(extra, collapse = ", "))
    for (k in c("give", "take")) if (!is.null(s[[k]]) && !s[[k]] %in% src$items$id)
      say("dialogo ", id, ": oggetto inesistente ", s[[k]])
    if (!is.null(s$battle) && !s$battle %in% trainers) say("dialogo ", id, ": sfidante inesistente ", s$battle)
    bad <- setdiff(unlist(s$choose_starter), src$creatures$id)
    if (length(bad)) say("dialogo ", id, ": creatura inesistente ", paste(bad, collapse = ", "))
    set_flags <- c(set_flags, s$set)
  }
  for (t in src$trainers) for (m in t$party) if (!m$creature_id %in% src$creatures$id)
    say("sfidante ", t$id, ": creatura inesistente ", m$creature_id)
  used <- unlist(lapply(src$maps, function(m) lapply(m$objects, function(o)
    c(unlist(o$when), unlist(lapply(o$events, `[[`, "when"))))))
  never <- setdiff(sub("^!", "", unique(used)), set_flags)
  if (length(never)) say("flag usati ma mai impostati: ", paste(never, collapse = ", "))
  p
}

#' Vettore di problemi; vuoto se i dati sono validi.
validate_all <- function(src, sprites_dir = NULL) {
  p <- c(bad_ids(src$tiles, "tile"), bad_ids(src$items, "oggetti"),
         validate_moves(src), validate_creatures(src, sprites_dir), validate_story(src))
  if (!src$rules$start_map %in% names(src$maps)) p <- c(p, "regole: mappa iniziale inesistente")
  back <- src$rules$respawn
  if (!back$map %in% names(src$maps)) p <- c(p, "regole: mappa di risveglio inesistente")
  else if (length(unique(nchar(unlist(src$maps[[back$map]]$rows)))) == 1 &&
           !isTRUE(tryCatch(reachable_cells(src$maps[[back$map]], src$tiles)[back$y + 1, back$x + 1], error = function(e) FALSE)))
    p <- c(p, "regole: punto di risveglio non raggiungibile")
  for (n in names(src$maps)) {
    if (!identical(src$maps[[n]]$id, n)) p <- c(p, paste0("mappa ", n, ": id diverso dal nome del file"))
    p <- c(p, validate_map(src$maps[[n]], src, sprites_dir))
  }
  p
}
