# Dalla cartella RPG_Project:  Rscript tests/testthat.R
if (!l10n_info()$`UTF-8`) Sys.setlocale("LC_CTYPE", "C.UTF-8")
testthat::test_dir("tests/testthat", stop_on_failure = TRUE)
