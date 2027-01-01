test_that("i dati del gioco sono validi", expect_equal(validate_all(src, SPRITES), character()))

broken <- function(change) { s <- src; s <- change(s); validate_all(s, SPRITES) }
test_that("ogni riferimento rotto viene segnalato", {
  expect_match(broken(function(s) { s$creatures$learnset[1] <- "99:1"; s }), "mosse inesistenti: 99", all = FALSE)
  expect_match(broken(function(s) { s$creatures$id[2] <- 1; s }), "duplicati", all = FALSE)
  expect_match(broken(function(s) { s$creatures$hp[1] <- NA; s }), "hp fuori", all = FALSE)
  expect_match(broken(function(s) { s$creatures$sprite[1] <- "boh"; s }), "sprite mancante", all = FALSE)
  expect_match(broken(function(s) { s$moves$type[1] <- "Pietra"; s }), "tipo sconosciuto", all = FALSE)
  expect_match(broken(function(s) { s$dialogues$gate <- NULL; s }), "dialogo inesistente gate", all = FALSE)
  expect_match(broken(function(s) { s$maps$house_01 <- NULL; s }), "mappa inesistente house_01", all = FALSE)
  expect_match(broken(function(s) { s$maps$town_01$rows[[3]] <- "TTT"; s }), "lunghezza diversa", all = FALSE)
  expect_match(broken(function(s) { s$maps$town_01$spawn$x <- 0L; s }), "spawn", all = FALSE)
  expect_match(broken(function(s) { s$maps$route_01 <- set_tile(s$maps$route_01, 11, 11, "~"); s }), "irraggiungibile", all = FALSE)
})
test_that("l'esportazione si blocca senza scrivere nulla", {
  s <- src; s$creatures$type1[1] <- "Pietra"; out <- tempfile()
  expect_error(export_game_data(s, out, SPRITES), "bloccata")
  expect_false(dir.exists(out))
})
test_that("i dati esportati in game/ sono aggiornati", {
  out <- tempfile(); export_game_data(src, out, SPRITES)
  for (f in list.files(out, recursive = TRUE))
    expect_identical(readLines(file.path(out, f)), readLines(file.path(root, "game", "data", f)), info = f)
})
test_that("le mappe sopravvivono a salvataggio e rilettura", {
  dir <- tempfile(); dir.create(file.path(dir, "maps"), recursive = TRUE)
  save_map(src$maps$route_01, dir)
  expect_equal(read_json_list(file.path(dir, "maps", "route_01.json")), src$maps$route_01)
})
