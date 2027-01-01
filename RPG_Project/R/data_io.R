# Lettura e scrittura dei dati sorgente (data_src).

read_csv_utf8 <- function(path) {
  read.csv(path, stringsAsFactors = FALSE, encoding = "UTF-8",
           na.strings = "NA", check.names = FALSE)
}

read_json_list <- function(path) jsonlite::read_json(path, simplifyVector = FALSE)

write_json_pretty <- function(x, path) {
  dir.create(dirname(path), recursive = TRUE, showWarnings = FALSE)
  jsonlite::write_json(x, path, auto_unbox = TRUE, pretty = TRUE,
                       digits = NA, na = "null")
}

#' Carica tutto il contenuto sorgente in un'unica lista.
load_source <- function(src = "data_src") {
  map_files <- sort(list.files(file.path(src, "maps"), "\\.json$", full.names = TRUE))
  maps <- lapply(map_files, read_json_list)
  names(maps) <- tools::file_path_sans_ext(basename(map_files))
  moves <- read_csv_utf8(file.path(src, "moves", "moves.csv"))
  moves$effect[is.na(moves$effect)] <- ""
  list(
    creatures = read_csv_utf8(file.path(src, "creatures", "creatures.csv")),
    moves     = moves,
    tiles     = read_csv_utf8(file.path(src, "world", "tiles.csv")),
    items     = read_csv_utf8(file.path(src, "world", "items.csv")),
    rules     = read_json_list(file.path(src, "world", "rules.json")),
    trainers  = read_json_list(file.path(src, "world", "trainers.json")),
    dialogues = read_json_list(file.path(src, "world", "dialogues.json")),
    maps      = maps
  )
}

save_creatures <- function(df, src = "data_src") {
  write.csv(df, file.path(src, "creatures", "creatures.csv"),
            row.names = FALSE, fileEncoding = "UTF-8", na = "")
}

save_moves <- function(df, src = "data_src") {
  write.csv(df, file.path(src, "moves", "moves.csv"),
            row.names = FALSE, fileEncoding = "UTF-8", na = "")
}

save_map <- function(map, src = "data_src") {
  write_json_pretty(map, file.path(src, "maps", paste0(map$id, ".json")))
}
