test_that("il danno è positivo e cresce con la potenza", {
  d <- calculate_damage(level = 5, power = 40, attack = 30, defense = 20)
  expect_gt(d, 0)
  expect_gt(calculate_damage(5, 80, 30, 20), d)
  expect_gt(calculate_damage(5, 40, 30, 20, type_effect = 2), d)
  expect_true(is.finite(calculate_damage(5, 40, 30, 0)))
})
test_that("l'efficacia dei tipi segue il triangolo", {
  r <- src$rules
  expect_equal(type_effect(r, "Fire", "Grass"), r$strong_multiplier)
  expect_equal(type_effect(r, "Grass", "Fire"), r$weak_multiplier)
  expect_equal(type_effect(r, "Normal", "Water"), 1)
  expect_error(type_effect(r, "Pietra", "Water"))
})
test_that("cattura: più facile con pochi PS e con uno stato", {
  expect_gt(capture_chance(0.6, 1, 20), capture_chance(0.6, 20, 20))
  expect_gt(capture_chance(0.3, 10, 20, TRUE), capture_chance(0.3, 10, 20))
  expect_lte(capture_chance(1, 1, 20, TRUE), 0.95)
})
test_that("esperienza crescente", {
  expect_true(all(diff(exp_for_level(1:30)) > 0))
  expect_gt(exp_gain(90, 5, 1.5), exp_gain(90, 5))
})
test_that("lo status riduce PS e si applica solo una volta", {
  a <- make_creature(src, 1, 5); b <- make_creature(src, 2, 5)
  b$status <- "burn"; b$pp[] <- 0; a$pp[] <- 0; before <- b$hp
  a$attack <- 1
  resolve_turn(src, a, b, 0, 0, function() 0.9)
  expect_lt(b$hp, before)
  expect_equal(b$status, "burn")
})
test_that("il fuoco non si scotta", {
  a <- make_creature(src, 1, 5); b <- make_creature(src, 1, 5)
  perform_move(src, a, b, match(1, a$moves), function() 0.07)
  expect_equal(b$status, "")
  g <- make_creature(src, 2, 20)
  perform_move(src, a, g, match(1, a$moves), function() 0.07)
  expect_equal(g$status, "burn")
})
test_that("stesso seed, stesso combattimento", {
  expect_identical(simulate_battle(src, 1, 3, seed = 99), simulate_battle(src, 1, 3, seed = 99))
  expect_false(identical(simulate_battle(src, 1, 3, seed = 99), simulate_battle(src, 1, 3, seed = 100)))
})
