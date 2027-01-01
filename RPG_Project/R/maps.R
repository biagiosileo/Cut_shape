# Mappe: dalle righe di caratteri (data_src) ai layer numerici (game/data).

map_chars <- function(map) do.call(rbind, strsplit(unlist(map$rows), "", fixed = TRUE))

map_ground <- function(map, tiles) {
  ch <- map_chars(map)
  matrix(tiles$id[match(ch, tiles$char)], nrow = nrow(ch))
}

compile_map <- function(map, tiles) {
  g <- map_ground(map, tiles)
  collision <- matrix(as.integer(tiles$solid[match(g, tiles$id)]), nrow = nrow(g))
  out <- list(id = map$id, name = map$name, width = ncol(g), height = nrow(g),
              tile_size = map$tile_size,
              layers = list(ground = g, collision = collision),
              spawn = map$spawn)
  if (!is.null(map$encounters)) out$encounters <- map$encounters
  out$objects <- map$objects
  out
}

set_tile <- function(map, x, y, char) {
  row <- map$rows[[y + 1]]
  substr(row, x + 1, x + 1) <- char
  map$rows[[y + 1]] <- row
  map
}

blocking_types <- c("npc", "prop", "item")

#' Celle raggiungibili a piedi dallo spawn. Gli oggetti con condizione `when`
#' possono sparire, quindi non contano come ostacoli permanenti.
reachable_cells <- function(map, tiles) {
  g <- map_ground(map, tiles)
  free <- matrix(tiles$solid[match(g, tiles$id)] == 0, nrow = nrow(g))
  for (o in map$objects) {
    if (o$type %in% blocking_types && is.null(o$when)) free[o$y + 1, o$x + 1] <- FALSE
  }
  seen <- matrix(FALSE, nrow(g), ncol(g))
  queue <- list(c(map$spawn$y + 1, map$spawn$x + 1))
  seen[map$spawn$y + 1, map$spawn$x + 1] <- TRUE
  while (length(queue)) {
    p <- queue[[1]]; queue <- queue[-1]
    for (d in list(c(0, 1), c(0, -1), c(1, 0), c(-1, 0))) {
      q <- p + d
      if (q[1] < 1 || q[2] < 1 || q[1] > nrow(g) || q[2] > ncol(g)) next
      if (free[q[1], q[2]] && !seen[q[1], q[2]]) {
        seen[q[1], q[2]] <- TRUE
        queue[[length(queue) + 1]] <- q
      }
    }
  }
  seen
}
