# Regole pure. Ogni funzione ha la sua gemella in game/js/battle.js:
# i test di parità (tests/js/parity.test.mjs) verificano che coincidano.

#' Generatore Park-Miller: stesso seed, stessa sequenza in R e in JavaScript.
make_rng <- function(seed) {
  state <- seed %% 2147483647
  if (state <= 0) state <- state + 2147483646
  function() {
    state <<- (state * 48271) %% 2147483647
    state / 2147483647
  }
}

calculate_damage <- function(level, power, attack, defense,
                             stab = 1, type_effect = 1, random_factor = 1) {
  base <- (((2 * level / 5 + 2) * power * attack / max(1, defense)) / 50) + 2
  floor(base * stab * type_effect * random_factor)
}

#' Probabilità che una creatura selvatica accetti la campanella.
capture_chance <- function(catch_rate, hp, max_hp, has_status = FALSE) {
  min(0.95, catch_rate * (1 - 2 / 3 * hp / max_hp) * (if (has_status) 1.5 else 1))
}

#' Attacco effettivo dopo le riduzioni (stage 0..3).
staged_attack <- function(attack, stage) floor(attack * 2 / (2 + stage))
