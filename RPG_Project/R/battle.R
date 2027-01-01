# Motore di combattimento 1 contro 1 e simulazioni di bilanciamento.
# L'ordine delle chiamate a rng() fa parte delle regole: non cambiarlo senza
# aggiornare game/js/battle.js.

usable_slots <- function(f) which(f$pp > 0)

move_in_slot <- function(src, f, slot) {
  if (slot < 1) src$rules$struggle else get_move(src, f$moves[slot])
}

#' Scelta della mossa: la più efficace, con una quota di scelte casuali.
choose_move <- function(src, me, foe, rng) {
  slots <- usable_slots(me)
  if (!length(slots)) return(0)
  if (rng() < src$rules$ai_random_chance) return(slots[floor(rng() * length(slots)) + 1])
  best <- slots[1]; best_score <- -1
  for (s in slots) {
    m <- get_move(src, me$moves[s])
    score <- if (m$effect == "heal") {
      if (me$hp / me$max_hp < src$rules$ai_heal_below) 1000 else 0
    } else {
      m$power * m$accuracy * type_effect(src$rules, m$type, foe$creature$type1) *
        (if (m$type == me$creature$type1) src$rules$stab else 1)
    }
    if (score > best_score) { best <- s; best_score <- score }
  }
  best
}

perform_move <- function(src, me, foe, slot, rng) {
  r <- src$rules
  m <- move_in_slot(src, me, slot)
  if (slot >= 1) me$pp[slot] <- me$pp[slot] - 1
  if (m$effect == "heal") {
    me$hp <- min(me$max_hp, me$hp + max(1, floor(me$max_hp * r$heal_fraction)))
    return(invisible())
  }
  if (rng() * 100 >= m$accuracy) return(invisible())
  if (m$power > 0) {
    crit <- if (rng() < r$crit_chance) r$crit_multiplier else 1
    rf <- (r$random_min + (1 - r$random_min) * rng()) * crit
    d <- calculate_damage(me$level, m$power, staged_attack(me$attack, me$stage), foe$defense,
                          if (m$type == me$creature$type1) r$stab else 1,
                          type_effect(r, m$type, foe$creature$type1), rf)
    foe$hp <- max(0, foe$hp - max(1, d))
  }
  if (nzchar(m$effect) && foe$hp > 0 && rng() * 100 < m$effect_chance) {
    if (m$effect == "burn" && foe$status == "" && foe$creature$type1 != "Fire") foe$status <- "burn"
    if (m$effect == "attack_down" && foe$stage < r$max_attack_stage) foe$stage <- foe$stage + 1
  }
  invisible()
}

resolve_turn <- function(src, a, b, slot_a, slot_b, rng) {
  pa <- move_in_slot(src, a, slot_a)$priority
  pb <- move_in_slot(src, b, slot_b)$priority
  a_first <- if (pa != pb) pa > pb else if (a$speed != b$speed) a$speed > b$speed else rng() < 0.5
  if (a_first) {
    perform_move(src, a, b, slot_a, rng)
    if (b$hp > 0) perform_move(src, b, a, slot_b, rng)
  } else {
    perform_move(src, b, a, slot_b, rng)
    if (a$hp > 0) perform_move(src, a, b, slot_a, rng)
  }
  for (f in list(a, b)) if (f$hp > 0 && f$status == "burn") {
    f$hp <- max(0, f$hp - max(1, floor(f$max_hp * src$rules$burn_fraction)))
  }
  invisible()
}

simulate_battle <- function(src, id_a, id_b, level_a = 5, level_b = level_a,
                            seed = 1, max_turns = 100) {
  rng <- make_rng(seed)
  a <- make_creature(src, id_a, level_a)
  b <- make_creature(src, id_b, level_b)
  trace <- list(); turn <- 0
  while (a$hp > 0 && b$hp > 0 && turn < max_turns) {
    turn <- turn + 1
    slot_a <- choose_move(src, a, b, rng)
    slot_b <- choose_move(src, b, a, rng)
    resolve_turn(src, a, b, slot_a, slot_b, rng)
    trace[[turn]] <- c(a$hp, b$hp)
  }
  winner <- if (a$hp > 0 && b$hp > 0) "draw" else if (a$hp <= 0) "b" else "a"
  list(winner = winner, turns = turn, trace = trace, burned = a$status != "" || b$status != "")
}

#' Tutte le coppie di creature, n combattimenti ciascuna, seed riproducibili.
simulate_matrix <- function(src, level = 5, n = 200, seed = 1) {
  ids <- src$creatures$id
  grid <- expand.grid(a = ids, b = ids)
  rows <- lapply(seq_len(nrow(grid)), function(i) {
    res <- lapply(seq_len(n), function(k)
      simulate_battle(src, grid$a[i], grid$b[i], level, seed = seed + (i - 1) * n + k))
    data.frame(a = grid$a[i], b = grid$b[i],
               win_rate   = mean(vapply(res, function(x) x$winner == "a", NA)),
               mean_turns = mean(vapply(res, `[[`, 0, "turns")),
               burn_rate  = mean(vapply(res, `[[`, NA, "burned")))
  })
  out <- do.call(rbind, rows)
  out$name_a <- src$creatures$name[match(out$a, ids)]
  out$name_b <- src$creatures$name[match(out$b, ids)]
  out
}

#' Percentuale di vittorie media contro le ALTRE creature.
balance_summary <- function(m) {
  m <- m[m$a != m$b, ]
  agg <- aggregate(cbind(win_rate, mean_turns) ~ name_a, m, mean)
  names(agg) <- c("creatura", "vittorie", "turni_medi")
  agg[order(-agg$vittorie), ]
}
