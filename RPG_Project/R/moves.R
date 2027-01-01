# Mosse: accesso ai dati ed efficacia dei tipi.

get_move <- function(src, id) {
  i <- match(id, src$moves$id)
  if (is.na(i)) stop("mossa sconosciuta: ", id)
  lapply(src$moves, `[[`, i)
}

type_effect <- function(rules, attack_type, defend_type) {
  t <- rules$types[[attack_type]]
  if (is.null(t)) stop("tipo sconosciuto: ", attack_type)
  if (defend_type %in% unlist(t$strong)) return(rules$strong_multiplier)
  if (defend_type %in% unlist(t$weak))   return(rules$weak_multiplier)
  1
}
