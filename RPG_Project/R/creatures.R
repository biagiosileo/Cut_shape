# Creature: statistiche, mosse apprese, esperienza.

#' "4:1|1:1|6:7" -> data.frame(move_id, level)
parse_learnset <- function(text) {
  parts <- strsplit(strsplit(text, "|", fixed = TRUE)[[1]], ":", fixed = TRUE)
  if (!length(parts) || any(lengths(parts) != 2)) stop("learnset non valido: ", text)
  out <- data.frame(move_id = suppressWarnings(as.integer(vapply(parts, `[`, "", 1))),
                    level   = suppressWarnings(as.integer(vapply(parts, `[`, "", 2))))
  if (anyNA(out)) stop("learnset non valido: ", text)
  out
}

stat_at_level <- function(base, level) floor(2 * base * level / 100) + 5
hp_at_level   <- function(base, level) floor(2 * base * level / 100) + 2 * level + 15

exp_for_level <- function(level) level^3
exp_gain <- function(base_exp, level, multiplier = 1) floor(base_exp * level / 7 * multiplier)

moves_at_level <- function(creature, level) {
  ls <- parse_learnset(creature$learnset)
  utils::tail(ls$move_id[ls$level <= level], 4)
}

make_creature <- function(src, id, level) {
  cr <- src$creatures[src$creatures$id == id, ]
  if (nrow(cr) != 1) stop("creatura sconosciuta: ", id)
  moves <- moves_at_level(cr, level)
  e <- new.env(parent = emptyenv())
  e$creature <- as.list(cr)
  e$level    <- level
  e$max_hp   <- hp_at_level(cr$hp, level)
  e$hp       <- e$max_hp
  e$attack   <- stat_at_level(cr$attack, level)
  e$defense  <- stat_at_level(cr$defense, level)
  e$speed    <- stat_at_level(cr$speed, level)
  e$moves    <- moves
  e$pp       <- src$moves$pp[match(moves, src$moves$id)]
  e$status   <- ""
  e$stage    <- 0
  e
}
