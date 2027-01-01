# Uso, dalla cartella RPG_Project:  Rscript scripts/build.R [--sprites]
if (!l10n_info()$`UTF-8`) Sys.setlocale("LC_CTYPE", "C.UTF-8")
if (!file.exists("app.R")) stop("Eseguire dalla cartella RPG_Project")
for (f in list.files("R", "\\.R$", full.names = TRUE)) source(f, encoding = "UTF-8")
if ("--sprites" %in% commandArgs(TRUE)) { build_sprites(); cat("Sprite rigenerati\n") }
src <- load_source()
export_game_data(src)
export_fixtures(src)
build_standalone()
cat("Dati validati ed esportati. Cache:", build_service_worker(), "\n")
