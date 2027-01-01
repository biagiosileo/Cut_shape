test_that("nessuna creatura domina e gli scontri durano il giusto", {
  for (level in c(5, 10)) {
    m <- simulate_matrix(src, level, n = 150, seed = 2027)
    b <- balance_summary(m)
    expect_true(all(b$vittorie > 0.3 & b$vittorie < 0.7), info = paste(level, paste(b$creatura, round(b$vittorie, 2), collapse = " ")))
    expect_true(all(b$turni_medi >= 2 & b$turni_medi <= 12))
    # Il tipo favorevole conta molto, ma non deve decidere ogni scontro:
    # le medie da sole nasconderebbero un "sasso, carta, forbice" puro.
    type <- src$creatures$type1
    strong <- mapply(function(a, b) type_effect(src$rules, type[a], type[b]) > 1, m$a, m$b)
    expect_true(all(m$win_rate[strong] >= 0.65 & m$win_rate[strong] <= 0.98), info = paste(level, paste(m$win_rate[strong], collapse = " ")))
  }
})
