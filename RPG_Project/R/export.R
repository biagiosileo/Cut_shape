# Esportazione verso game/. Si ferma se la validazione trova problemi.

export_game_data <- function(src, out_dir = "game/data", sprites_dir = "game/assets/sprites") {
  problems <- validate_all(src, sprites_dir)
  if (length(problems)) stop("Esportazione bloccata:\n- ", paste(problems, collapse = "\n- "), call. = FALSE)

  creatures <- lapply(seq_len(nrow(src$creatures)), function(i) {
    r <- as.list(src$creatures[i, ])
    r$learnset <- parse_learnset(r$learnset)
    r
  })
  tiles <- src$tiles
  tiles$solid <- tiles$solid == 1
  tiles$encounter <- tiles$encounter == 1
  write <- function(x, name) {
    path <- file.path(out_dir, name)
    dir.create(dirname(path), recursive = TRUE, showWarnings = FALSE)
    jsonlite::write_json(x, path, auto_unbox = TRUE, pretty = 1, digits = NA)
  }
  write(creatures, "creatures.json")
  write(src$moves, "moves.json")
  write(tiles, "tiles.json")
  write(src$items, "items.json")
  write(src$rules, "rules.json")
  write(src$trainers, "trainers.json")
  write(src$dialogues, "dialogues.json")
  write(I(names(src$maps)), "maps/index.json")
  for (m in src$maps) write(compile_map(m, src$tiles), paste0("maps/", m$id, ".json"))
  invisible(TRUE)
}

#' Casi di prova calcolati da R e verificati dal runtime JavaScript.
export_fixtures <- function(src, path = "tests/js/fixtures.json") {
  rng <- make_rng(42)
  ids <- src$creatures$id
  grid <- expand.grid(a = ids, b = ids, level = c(5, 12), seed = c(7, 1234, 987654))
  dmg <- expand.grid(level = c(1, 5, 30), power = c(30, 42), attack = c(6, 41), defense = c(7, 38),
                     stab = c(1, 1.25), effect = c(0.6, 1.5), random = c(0.85, 1.4321))
  cap <- expand.grid(rate = c(0.2, 0.6, 1), hp = c(1, 10, 20), status = c(FALSE, TRUE))
  write_json_pretty(list(
    rng = lapply(1:20, function(i) rng()),
    damage = cbind(dmg, result = mapply(calculate_damage, dmg$level, dmg$power, dmg$attack,
                                        dmg$defense, dmg$stab, dmg$effect, dmg$random)),
    capture = cbind(cap, result = mapply(capture_chance, cap$rate, cap$hp, 20, cap$status)),
    exp = lapply(c(2, 5, 13), function(l) list(level = l, gain = exp_gain(90, l, 1.5))),
    battles = lapply(seq_len(nrow(grid)), function(i) {
      g <- as.list(grid[i, ])
      r <- simulate_battle(src, g$a, g$b, g$level, seed = g$seed)
      c(g, r[c("winner", "turns", "trace")])
    })
  ), path)
}

#' Genera il Service Worker con l'elenco reale dei file e una versione che
#' cambia quando cambia un qualsiasi file: niente cache dimenticate.
build_service_worker <- function(game_dir = "game", template = "scripts/service-worker.template.js") {
  files <- sort(list.files(game_dir, recursive = TRUE), method = "radix")
  files <- setdiff(files, c("service-worker.js", grep("\\.(md|txt)$", files, value = TRUE)))
  tpl <- paste(readLines(template, encoding = "UTF-8"), collapse = "\n")
  tmp <- tempfile(); on.exit(unlink(tmp))
  writeLines(c(tpl, files, unname(tools::md5sum(file.path(game_dir, files)))), tmp)
  version <- substr(unname(tools::md5sum(tmp)), 1, 10)
  list_js <- paste0('  "./', c("", files), '"', collapse = ",\n")
  out <- sub("__FILES__", list_js, sub("__VERSION__", version, tpl, fixed = TRUE), fixed = TRUE)
  writeLines(enc2utf8(out), file.path(game_dir, "service-worker.js"), useBytes = TRUE)
  version
}

#' Tutto il gioco in un solo file HTML, leggibile e senza strumenti esterni.
#' Ogni modulo diventa una funzione che restituisce le proprie esportazioni.
build_standalone <- function(game_dir = "game", out = "dist/borgo-lumina.html") {
  text <- function(f) paste(readLines(file.path(game_dir, f), encoding = "UTF-8"), collapse = "\n")
  uri <- function(f, mime) paste0("data:", mime, ";base64,",
    gsub("\n", "", jsonlite::base64_enc(readBin(file.path(game_dir, f), "raw", 1e7)), fixed = TRUE))
  swap <- function(x, from, to) {
    if (!grepl(from, x, fixed = TRUE)) stop("build_standalone: manca ", from)
    sub(from, to, x, fixed = TRUE)
  }
  files <- list.files(game_dir, recursive = TRUE)
  images <- grep("^assets/(sprites|tiles)/|battle-bg", files, value = TRUE)
  json <- grep("^data/", files, value = TRUE)
  entries <- c(
    vapply(images, function(f) sprintf('"./%s": "%s"', f, uri(f, "image/png")), ""),
    vapply(json, function(f) sprintf('"./%s": %s', f, text(f)), ""))

  names_js <- sub("\\.js$", "", basename(grep("^js/", files, value = TRUE)))
  src <- lapply(names_js, function(n) text(file.path("js", paste0(n, ".js"))))
  names(src) <- names_js
  import_re <- 'import \\{([^}]*)\\} from "\\./([a-z_]+)\\.js";'
  deps <- lapply(src, function(s) sub(import_re, "\\2", regmatches(s, gregexpr(import_re, s))[[1]]))
  order <- character()
  while (length(order) < length(src)) {
    ready <- setdiff(names(src)[vapply(deps, function(d) all(d %in% order), NA)], order)
    if (!length(ready)) stop("build_standalone: import circolari")
    order <- c(order, ready)
  }
  modules <- vapply(order, function(n) {
    s <- src[[n]]
    exports <- sub("^export (async )?(function|const) ", "",
                   regmatches(s, gregexpr("(?m)^export (async )?(function|const) \\w+", s, perl = TRUE))[[1]])
    s <- gsub(import_re, "const {\\1} = M.\\2;", s)
    s <- gsub("(?m)^export ", "", s, perl = TRUE)
    if (grepl("(?m)^import ", s, perl = TRUE)) stop("build_standalone: import non riconosciuto in ", n)
    sprintf("// ---- %s.js\nM.%s = (() => {\n%s\nreturn { %s };\n})();", n, n, s, paste(exports, collapse = ", "))
  }, "")
  js <- paste(c('"use strict";', paste0("globalThis.LUMINA_FILES = {\n", paste(entries, collapse = ",\n"), "\n};"),
                "const M = {};", modules), collapse = "\n")
  js <- gsub("</script", "<\\/script", js, fixed = TRUE)
  css <- swap(text("css/game.css"), "../assets/fonts/jersey-15.woff2", uri("assets/fonts/jersey-15.woff2", "font/woff2"))

  html <- text("index.html")
  html <- swap(html, '<link rel="manifest" href="./manifest.webmanifest">\n', "")
  html <- swap(html, "./assets/icon-192.png", uri("assets/icon-192.png", "image/png"))
  html <- swap(html, '<link rel="apple-touch-icon" href="./assets/icon-180.png">\n', "")
  parts <- strsplit(html, '<link rel="stylesheet" href="./css/game.css">', fixed = TRUE)[[1]]
  tail <- strsplit(parts[2], '<script type="module" src="./js/main.js"></script>', fixed = TRUE)[[1]]
  dir.create(dirname(out), recursive = TRUE, showWarnings = FALSE)
  writeLines(enc2utf8(c(parts[1], "<style>", css, "</style>", tail[1], "<script>", js, "</script>", tail[2])), out, useBytes = TRUE)
  invisible(out)
}
