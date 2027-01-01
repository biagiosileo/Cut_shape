root <- normalizePath(file.path("..", ".."))
for (f in list.files(file.path(root, "R"), "\\.R$", full.names = TRUE)) source(f, encoding = "UTF-8")
src <- load_source(file.path(root, "data_src"))
SPRITES <- file.path(root, "game", "assets", "sprites")
