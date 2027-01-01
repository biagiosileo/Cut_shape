# Pixel art originale generata da codice. Serve solo per rigenerare i PNG
# (Rscript scripts/build.R --sprites) e richiede il pacchetto 'png'.
# I PNG si possono anche ridisegnare in Pixelorama mantenendo nome e dimensioni.

px_new <- function(w, h, fill = NA_character_) matrix(fill, h, w)

px_rect <- function(m, x, y, w, h, col) { # coordinate da 0
  m[seq(y + 1, length.out = h), seq(x + 1, length.out = w)] <- col; m
}

px_dots <- function(m, xs, ys, col) { m[cbind(ys + 1, xs + 1)] <- col; m }

#' Ellisse ombreggiata: `ramp` va dal tono più chiaro al più scuro.
px_ellipse <- function(m, cx, cy, rx, ry, ramp) {
  x <- (col(m) - 0.5 - cx) / rx; y <- (row(m) - 0.5 - cy) / ry
  r2 <- x^2 + y^2
  light <- -0.45 * x - 0.7 * y + 0.5 * sqrt(pmax(0, 1 - r2))
  idx <- pmin(length(ramp), pmax(1, ceiling((0.95 - light) / 1.75 * length(ramp))))
  inside <- r2 <= 1
  m[inside] <- ramp[idx[inside]]
  m
}

#' Poligono pieno (punti in coordinate pixel).
px_poly <- function(m, xs, ys, col) {
  px <- col(m) - 0.5; py <- row(m) - 0.5
  inside <- matrix(FALSE, nrow(m), ncol(m)); j <- length(xs)
  for (i in seq_along(xs)) {
    cross <- ((ys[i] > py) != (ys[j] > py)) &
      (px < (xs[j] - xs[i]) * (py - ys[i]) / (ys[j] - ys[i] + 1e-9) + xs[i])
    inside <- xor(inside, cross); j <- i
  }
  m[inside] <- col
  m
}

px_outline <- function(m, col) {
  f <- !is.na(m); h <- nrow(m); w <- ncol(m)
  n <- rbind(f[-1, ], FALSE) | rbind(FALSE, f[-h, ]) | cbind(f[, -1], FALSE) | cbind(FALSE, f[, -w])
  m[n & !f] <- col
  m
}

px_ascii <- function(rows, pal) {
  ch <- do.call(rbind, strsplit(rows, "", fixed = TRUE))
  matrix(unname(pal[ch]), nrow(ch))
}

px_flip <- function(m) m[, rev(seq_len(ncol(m)))]
px_scale <- function(m, k) m[rep(seq_len(nrow(m)), each = k), rep(seq_len(ncol(m)), each = k)]
px_over <- function(base, top, x, y) {
  r <- seq(y + 1, length.out = nrow(top)); c <- seq(x + 1, length.out = ncol(top))
  part <- base[r, c]; part[!is.na(top)] <- top[!is.na(top)]
  base[r, c] <- part
  base
}

px_save <- function(m, path) {
  if (!requireNamespace("png", quietly = TRUE)) stop("Installare il pacchetto 'png'")
  dir.create(dirname(path), recursive = TRUE, showWarnings = FALSE)
  rgb <- grDevices::col2rgb(ifelse(is.na(m), "#000000", m)) / 255
  a <- array(0, c(dim(m), 4))
  for (k in 1:3) a[, , k] <- rgb[k, ]
  a[, , 4] <- as.numeric(!is.na(m))
  png::writePNG(a, path)
}

# ---- Tile 16x16 ------------------------------------------------------------

make_tiles <- function() {
  grass <- px_dots(px_new(16, 16, "#8fbf5a"), c(2, 3, 9, 13, 6, 11, 1, 14), c(3, 4, 2, 6, 9, 12, 12, 13), "#7cae4d")
  grass <- px_dots(grass, c(3, 10, 7, 12), c(3, 2, 9, 12), "#a5d06c")
  flowers <- grass
  for (p in list(c(4, 5, "#f7ede0"), c(11, 9, "#f2795e"), c(6, 12, "#f6cf57"))) {
    x <- as.integer(p[1]); y <- as.integer(p[2])
    flowers <- px_dots(flowers, x + c(-1, 1, 0, 0), y + c(0, 0, -1, 1), p[3])
    flowers <- px_dots(flowers, x, y, "#c98a2b")
  }
  path <- px_dots(px_new(16, 16, "#e3c68f"), c(3, 10, 6, 13, 1, 9), c(2, 5, 10, 12, 13, 14), "#cfae76")
  path <- px_dots(path, c(4, 11, 7), c(2, 5, 10), "#efd8a8")
  tall <- px_new(16, 16, "#5d9a45")
  for (y in c(1, 9)) for (x in c(0, 8)) {
    tall <- px_ascii_over(tall, c("..l...l.", ".ll..ll.", ".lm.lmm.", "llmmlmmd", "lmmdmmdd", "mmddmddd", "mdddddkd", ".dkddkk."),
                          c(l = "#b0d86a", m = "#7fbb4e", d = "#4c8a3f", k = "#386f3a", . = NA), x, y - 1)
  }
  tree <- px_ellipse(grass, 8, 14, 6.5, 2, "#5c8f45")
  tree <- px_rect(tree, 6, 11, 4, 4, "#7a4f35"); tree <- px_rect(tree, 8, 11, 2, 4, "#5f3b2b")
  tree <- px_ellipse(tree, 8, 6.5, 8, 6.7, "#234c3b")
  tree <- px_ellipse(tree, 8, 6, 7, 5.8, c("#7fc06a", "#58a05a", "#3d8150", "#2c6246"))
  tree <- px_dots(tree, c(5, 9, 11, 4, 7), c(3, 4, 7, 7, 8), "#8fce74")
  water <- function(s) {
    w <- px_new(16, 16, "#4a9fc4")
    for (r in list(c(2, 2), c(9, 5), c(4, 10), c(11, 13))) {
      xs <- (r[1] + s + 0:3) %% 16
      w <- px_dots(w, xs, rep(r[2], 4), "#8fd3e3"); w <- px_dots(w, (xs + 1) %% 16, rep(r[2] + 1, 4), "#3a87ad")
    }
    w
  }
  fence <- px_rect(grass, 0, 6, 16, 2, "#c79a62"); fence <- px_rect(fence, 0, 11, 16, 2, "#a97b49")
  for (x in c(2, 10)) { fence <- px_rect(fence, x, 3, 4, 12, "#dcb279"); fence <- px_rect(fence, x + 3, 3, 1, 12, "#8d6239") }
  roof <- px_new(16, 16, "#d65a45")
  for (i in 0:3) {
    roof <- px_rect(roof, 0, i * 4 + 3, 16, 1, "#a83b36")
    roof <- px_rect(roof, 0, i * 4, 16, 1, "#ea7d5f")
    roof <- px_dots(roof, (c(3, 11) + (i %% 2) * 4) %% 16, rep(i * 4 + 1, 2), "#a83b36")
    roof <- px_dots(roof, (c(3, 11) + (i %% 2) * 4) %% 16, rep(i * 4 + 2, 2), "#a83b36")
  }
  wall <- px_rect(px_new(16, 16, "#f3e3c3"), 0, 0, 16, 2, "#c9a983")
  wall <- px_rect(wall, 0, 14, 16, 2, "#9c8a7a"); wall <- px_dots(wall, c(3, 12, 7), c(6, 9, 11), "#e2cda6")
  window <- px_rect(wall, 3, 4, 10, 8, "#7a4f35"); window <- px_rect(window, 4, 5, 8, 6, "#ffd86b")
  window <- px_rect(window, 7, 5, 2, 6, "#7a4f35"); window <- px_rect(window, 4, 5, 3, 2, "#fff0b3")
  door <- px_rect(wall, 3, 2, 10, 14, "#5f3b2b"); door <- px_rect(door, 4, 3, 8, 13, "#a8683f")
  door <- px_rect(door, 7, 3, 1, 13, "#8a5233"); door <- px_dots(door, 10, 9, "#ffd86b")
  bridge <- px_new(16, 16, "#b98652")
  for (y in c(3, 7, 11, 15)) bridge <- px_rect(bridge, 0, y, 16, 1, "#855a37")
  bridge <- px_rect(bridge, 0, 0, 2, 16, "#6e4a30"); bridge <- px_rect(bridge, 14, 0, 2, 16, "#6e4a30")
  floor <- px_new(16, 16, "#cf9d68")
  for (y in c(3, 7, 11, 15)) floor <- px_rect(floor, 0, y, 16, 1, "#b58250")
  floor <- px_dots(floor, c(5, 5, 5, 12, 12, 12), c(0, 1, 2, 4, 5, 6), "#b58250")
  inner <- px_rect(px_new(16, 16, "#7d9c8d"), 0, 12, 16, 4, "#5f3b2b")
  for (x in c(3, 11)) inner <- px_rect(inner, x, 0, 2, 12, "#8eac9c")
  edge <- px_rect(px_new(16, 16, "#3a3048"), 0, 0, 16, 1, "#4a3f5a")
  mat <- px_rect(floor, 1, 2, 14, 12, "#a83b36"); mat <- px_rect(mat, 3, 4, 10, 8, "#ea7d5f")
  list(grass, flowers, path, tall, tree, water(0), fence, roof, wall, window, door, bridge, floor, inner, mat, water(3), edge)
}

px_ascii_over <- function(m, rows, pal, x, y) px_over(m, px_ascii(rows, pal), x, y)

# ---- Personaggi: 3 righe (giù, su, sinistra) x 3 fotogrammi ----------------

make_character <- function(hair, hair_d, coat, coat_d, scarf, pants, skin = "#f2c49b", boots = "#5b3a33") {
  pal <- c(O = "#2b2330", H = hair, h = hair_d, S = skin, E = "#2b2330", C = coat, D = coat_d,
           R = scarf, P = pants, B = boots, . = NA)
  legs <- list(
    c("....OPPPPPPO....", "....OPPOOPPO....", "....OBBOOBBO...."),
    c("....OPPPPPPO....", "....OPPOOBBO....", "....OBBO.OO....."),
    c("....OPPPPPPO....", "....OBBOOPPO....", ".....OO.OBBO...."))
  legs_side <- list(
    c("....OPPPPPPO....", "....OPPPPPPO....", "....OBBBBBO....."),
    c("....OPPPPPPO....", "...OPPOOPPO.....", "...OBBO.OBBO...."),
    c("....OPPPPPPO....", "....OPPPPPO.....", ".....OBBBO......"))
  front <- c("................", ".....OOOOOO.....", "....OHHHHHHO....", "...OHHHHHHHHO...", "...OHHHHHHhHO...",
             "...OHSHHSSHhO...", "...OSESSSSESO...", "...OSESSSSESO...", "....OSSSSSSO....", "...OCRRRRRRCO...",
             "..OCCCCRRCCCDO..", "..OSCCCCCCCDSO..", "...OCCDDDDDDO...")
  back <- c(front[1:4], rep("...OHHHHHHhhO...", 4), "....OHhhhhhO....", "...OCRRRRRRCO...",
            "..OCCCCCCCCCDO..", "..OSCCCCCCCDSO..", "...OCCDDDDDDO...")
  side <- c(front[1:3], "...OHHHHHHHHO...", "...OHHHHHHHhO...", "...OSSHHHHHhO...", "...OSESSHHHhO...",
            "...OSESSSHhhO...", "....OSSSSSHO....", "....ORRRRRRO....", "....OCCCCCDO....", "....OCCSSCDO....", "....OCDDDDDO....")
  row <- function(body, l) do.call(cbind, lapply(l, function(x) px_ascii(c(body, x), pal)))
  rbind(row(front, legs), row(back, legs), row(side, legs_side))
}

# ---- Creature 48x48, rivolte a sinistra ------------------------------------

eye <- function(m, x, y) {
  m <- px_rect(m, x, y, 3, 5, "#231b2b"); m <- px_dots(m, x, y + 1, "#ffffff"); px_dots(m, x + 1, y + 3, "#6b5a7d")
}

make_flamaro <- function() {
  o <- c("#ffc07a", "#fb9450", "#ea6a3c", "#c44a36"); cream <- c("#fff4d6", "#fbe3b5", "#e8c08c")
  m <- px_new(48, 48)
  m <- px_poly(m, c(31, 37, 44, 46, 41, 34), c(35, 37, 31, 22, 27, 31), "#c44a36")
  m <- px_poly(m, c(38, 37, 41, 42, 45, 47, 46, 42), c(26, 17, 20, 9, 16, 20, 27, 30), "#f0522f")
  m <- px_poly(m, c(40, 40, 42, 43, 45, 45, 42), c(26, 21, 22, 15, 20, 25, 28), "#ffb52e")
  m <- px_poly(m, c(41, 42, 44, 43), c(26, 21, 24, 27), "#fff0a0")
  m <- px_ellipse(m, 27, 40, 4, 4, o[3:4]); m <- px_ellipse(m, 33, 41, 4, 3.5, o[3:4])
  m <- px_ellipse(m, 25, 33, 10, 9, o); m <- px_ellipse(m, 21, 36, 6, 6.5, cream)
  m <- px_ellipse(m, 17, 42, 3.5, 3, o[2:4]); m <- px_ellipse(m, 25, 42.5, 3.5, 3, o[2:4])
  m <- px_poly(m, c(7, 8, 16), c(16, 2, 9), o[2]); m <- px_poly(m, c(9, 10, 14), c(13, 6, 10), "#7c2f33")
  m <- px_poly(m, c(21, 29, 29), c(9, 2, 17), o[3]); m <- px_poly(m, c(23, 27, 27), c(10, 6, 14), "#7c2f33")
  m <- px_ellipse(m, 18, 18, 12.5, 10.5, o); m <- px_ellipse(m, 13, 22.5, 7, 5, cream)
  m <- px_poly(m, c(15, 17, 19, 21, 18), c(8, 3, 6, 4, 11), "#ffb52e")
  m <- eye(m, 9, 15); m <- eye(m, 19, 15)
  m <- px_dots(m, c(12, 13, 14, 13), c(20, 20, 20, 21), "#231b2b"); m <- px_dots(m, c(11, 12, 14, 15), c(23, 24, 24, 23), "#8a3d33")
  m <- px_rect(m, 22, 21, 3, 2, "#ff8f78")
  px_outline(m, "#4a1f2e")
}

make_mossling <- function() {
  g <- c("#c6e27a", "#8fc458", "#5f9c48", "#3e7743"); s <- c("#d8cdb9", "#b3a593", "#8b7d74", "#655a5b")
  m <- px_new(48, 48)
  m <- px_ellipse(m, 15, 41, 5, 4, s[2:4]); m <- px_ellipse(m, 33, 41, 5, 4, s[2:4])
  m <- px_ellipse(m, 24, 29, 18, 14, s); m <- px_ellipse(m, 20, 34, 11, 7.5, s[1:3])
  m <- px_ellipse(m, 25, 21, 18, 10.5, g)
  for (p in list(c(9, 24, 4), c(16, 27, 3.5), c(25, 28, 4), c(34, 28, 4.5), c(41, 24, 3.5))) m <- px_ellipse(m, p[1], p[2], p[3], p[3], g[2:4])
  m <- px_dots(m, c(14, 18, 27, 32, 22, 36), c(16, 13, 15, 19, 20, 22), g[1])
  m <- px_rect(m, 25, 5, 2, 8, "#3e7743")
  m <- px_ellipse(m, 20, 6, 6, 3, g[1:3]); m <- px_ellipse(m, 32, 4.5, 6, 3, g[1:3])
  for (p in list(c(35, 14), c(13, 20))) {
    m <- px_ellipse(m, p[1], p[2], 2.6, 2.6, c("#ffe3ea", "#f59fb5")); m <- px_dots(m, p[1], p[2], "#f6cf57")
  }
  m <- eye(m, 12, 30); m <- eye(m, 23, 30)
  m <- px_dots(m, c(17, 18, 19, 20), c(36, 37, 37, 36), "#4b3f48"); m <- px_rect(m, 8, 35, 3, 2, "#f3a59a"); m <- px_rect(m, 27, 35, 3, 2, "#f3a59a")
  px_outline(m, "#26363a")
}

make_gocciolo <- function() {
  b <- c("#d4f6f5", "#86dbe6", "#4bb0d6", "#2f7fb8"); f <- c("#9be8d8", "#48b9b4", "#2d8b98")
  m <- px_new(48, 48)
  m <- px_poly(m, c(36, 46, 43, 47, 36), c(30, 24, 32, 39, 38), f[2]); m <- px_poly(m, c(37, 43, 41, 37), c(32, 28, 32, 35), f[1])
  m <- px_ellipse(m, 16, 43, 5, 3, f[2:3]); m <- px_ellipse(m, 28, 43, 5, 3, f[2:3])
  m <- px_poly(m, c(12, 19, 25, 27, 29, 34), c(20, 12, 3, 2, 9, 21), b[2])
  m <- px_ellipse(m, 23, 29, 16, 14.5, b)
  m <- px_poly(m, c(17, 24, 26, 24), c(17, 6, 5, 16), b[1])
  m <- px_ellipse(m, 19, 35, 9.5, 6.5, c("#ffffff", "#e3f8f6", "#bfe9ef"))
  m <- px_ellipse(m, 37, 26, 4, 5.5, f); m <- px_ellipse(m, 7, 31, 3.5, 5, f)
  m <- eye(m, 11, 25); m <- eye(m, 23, 25)
  m <- px_rect(m, 16, 31, 5, 2, "#1f4f7a"); m <- px_rect(m, 17, 33, 3, 1, "#f2795e")
  m <- px_rect(m, 7, 30, 3, 2, "#f59fb5"); m <- px_rect(m, 27, 30, 3, 2, "#f59fb5")
  m <- px_dots(m, c(31, 32, 33, 31), c(20, 21, 23, 36), "#ffffff")
  px_outline(m, "#1d3557")
}

# ---- Oggetti 16x16 ----------------------------------------------------------

make_props <- function() {
  ink <- "#2b2330"; e <- px_new(16, 16)
  berry <- px_ellipse(px_ellipse(e, 6, 10, 3.6, 3.6, c("#ff9d8a", "#e2473f", "#a82b3c")), 11, 11, 3.2, 3.2, c("#ff9d8a", "#e2473f", "#a82b3c"))
  berry <- px_rect(berry, 8, 3, 1, 5, "#7a4f35"); berry <- px_ellipse(berry, 11, 4, 3, 1.8, c("#a5d06c", "#4c8a3f"))
  bell <- px_poly(e, c(5, 6.5, 9.5, 11, 13, 3), c(5, 3, 3, 5, 12, 12), "#f3bd3f"); bell <- px_rect(bell, 5, 5, 2, 6, "#ffe28a")
  bell <- px_rect(bell, 3, 11, 10, 1, "#c98a2b"); bell <- px_rect(bell, 7, 12, 2, 2, "#8d5a2a"); bell <- px_rect(bell, 7, 1, 2, 2, "#e2473f")
  lantern <- px_rect(e, 4, 4, 8, 10, "#7a4f35"); lantern <- px_rect(lantern, 5, 5, 6, 7, "#ffb52e")
  lantern <- px_rect(lantern, 6, 6, 4, 5, "#fff0a0"); lantern <- px_rect(lantern, 6, 2, 4, 2, "#5f3b2b"); lantern <- px_rect(lantern, 7, 1, 2, 1, "#5f3b2b")
  sign <- px_rect(e, 7, 9, 2, 6, "#7a4f35"); sign <- px_rect(sign, 2, 3, 12, 7, "#dcb279")
  sign <- px_rect(sign, 4, 5, 8, 1, "#8d6239"); sign <- px_rect(sign, 4, 7, 6, 1, "#8d6239")
  ft <- px_ellipse(e, 8, 11, 7, 4.2, c("#e7dfd2", "#b9b0a8", "#8d8588")); ft <- px_ellipse(ft, 8, 10, 5.3, 2.6, c("#bdeef2", "#5db7d3"))
  ft <- px_rect(ft, 7, 4, 2, 6, "#cfc6bb"); ft <- px_dots(ft, c(5, 10, 4, 11, 7, 8), c(3, 3, 5, 5, 2, 2), "#bdeef2")
  bed <- px_rect(e, 1, 1, 14, 14, "#7a4f35"); bed <- px_rect(bed, 2, 2, 12, 12, "#f7ede0")
  bed <- px_rect(bed, 2, 7, 12, 7, "#d65a45"); bed <- px_rect(bed, 2, 7, 12, 2, "#f2a183")
  lapply(list(berry = berry, bell = bell, lantern = lantern, sign = sign, fountain = ft, bed = bed), px_outline, ink)
}

make_battle_bg <- function() {
  m <- px_new(240, 160)
  sky <- c("#f7b88a", "#f9c795", "#fbd7a4", "#fce6b8", "#fdf0cb")
  for (i in seq_along(sky)) m <- px_rect(m, 0, (i - 1) * 14, 240, 14, sky[i])
  m <- px_ellipse(m, 172, 46, 15, 15, "#fff8df")
  m <- px_rect(m, 0, 70, 240, 90, "#9cc765")
  m <- px_ellipse(m, 50, 82, 78, 26, "#c98f83"); m <- px_ellipse(m, 190, 84, 82, 22, "#b97f7f")
  for (x in seq(-4, 244, 13)) m <- px_ellipse(m, x, 76 + (x * 7) %% 5, 10, 11, c("#6fae63", "#4b8d58", "#356f4d"))
  m <- px_rect(m, 0, 82, 240, 78, "#9cc765")
  for (i in 0:5) m <- px_rect(m, 0, 84 + i * 13, 240, 1 + i %/% 2, "#8dba58")
  pad <- function(m, x, y, rx, ry) px_ellipse(px_ellipse(m, x, y + 3, rx, ry, "#6d9a48"), x, y, rx, ry, "#c5dd84")
  pad(pad(m, 176, 88, 46, 9), 62, 128, 54, 11)
}

make_icon <- function(size, pad = 0.12) {
  inner <- 64
  m <- px_new(inner, inner, "#e2553d")
  m <- px_ellipse(m, 32, 34, 27, 27, "#ffd86b"); m <- px_ellipse(m, 32, 34, 23, 23, "#ffe9a8")
  m <- px_over(m, make_flamaro(), 8, 9)
  idx <- ceiling(seq_len(size) / size * inner)
  m[idx, idx]
}

build_sprites <- function(out = "game/assets") {
  sp <- file.path(out, "sprites")
  px_save(do.call(cbind, make_tiles()), file.path(out, "tiles", "tiles.png"))
  chars <- list(
    player   = make_character("#6b3f2e", "#4e2c26", "#3f8f8c", "#2c6a70", "#f6cf57", "#4a4668"),
    ortensia = make_character("#e9e4ea", "#bdb5c6", "#8e5a9c", "#6a3f7c", "#f2a7b8", "#6a3f7c"),
    tommaso  = make_character("#f0b64c", "#c98a2b", "#4f8fce", "#356aa6", "#f7ede0", "#8d6239"),
    lia      = make_character("#2f3a5c", "#202844", "#f7ede0", "#d8c5ae", "#5d9a45", "#5d6f9a", "#c98e68"),
    rino     = make_character("#b8432f", "#8a2e2b", "#4b4453", "#332d3c", "#e2553d", "#7c6a58"))
  for (n in names(chars)) px_save(chars[[n]], file.path(sp, paste0(n, ".png")))
  props <- make_props()
  for (n in names(props)) px_save(props[[n]], file.path(sp, paste0(n, ".png")))
  px_save(make_flamaro(), file.path(sp, "flamaro.png"))
  px_save(make_mossling(), file.path(sp, "mossling.png"))
  px_save(make_gocciolo(), file.path(sp, "gocciolo.png"))
  px_save(make_battle_bg(), file.path(out, "battle-bg.png"))
  for (s in c(180, 192, 512)) px_save(make_icon(s), file.path(out, paste0("icon-", s, ".png")))
  invisible(TRUE)
}
