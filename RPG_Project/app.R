# Borgo Lumina: editor e anteprima.  Avvio: shiny::runApp()
# I file in R/ vengono caricati automaticamente da Shiny.
library(shiny)

SPRITES <- "game/assets/sprites"
addResourcePath("game", normalizePath("game"))

creature_fields <- function(src) {
  list(
    name = list("Nome", "text"), type1 = list("Tipo", "select", names(src$rules$types)),
    hp = list("PS base", "num"), attack = list("Attacco", "num"), defense = list("Difesa", "num"),
    speed = list("Velocità", "num"), base_exp = list("Esperienza ceduta", "num"),
    catch_rate = list("Facilità di cattura (0-1)", "num"),
    sprite = list("Sprite", "select", tools::file_path_sans_ext(list.files(SPRITES, "\\.png$"))),
    learnset = list("Mosse (id:livello, separate da |)", "text"), description = list("Descrizione", "text"))
}
move_fields <- function(src) {
  list(
    name = list("Nome", "text"), type = list("Tipo", "select", names(src$rules$types)),
    power = list("Potenza", "num"), accuracy = list("Precisione", "num"), pp = list("PP", "num"),
    priority = list("Priorità", "num"), category = list("Categoria", "select", c("attack", "status")),
    effect = list("Effetto", "select", c("nessuno" = "", "scottatura" = "burn", "cura" = "heal", "riduce attacco" = "attack_down")),
    effect_chance = list("Probabilità effetto (%)", "num"))
}

# ---- Modulo: editor di una tabella ------------------------------------------
editor_ui <- function(id, singular) {
  ns <- NS(id)
  tagList(
    div(class = "bar", uiOutput(ns("pick")), actionButton(ns("new"), paste("Duplica come nuova", singular))),
    uiOutput(ns("form")),
    div(class = "bar", actionButton(ns("save"), "Salva", class = "main"), textOutput(ns("msg"), inline = TRUE)),
    tableOutput(ns("table")))
}

editor_server <- function(id, src, table, fields, write) {
  moduleServer(id, function(input, output, session) {
    selected <- reactiveVal(NULL)
    msg <- reactiveVal("")
    draft <- reactiveVal(NULL) # riga nuova non ancora salvata
    rows <- reactive({
      d <- src()[[table]]
      if (is.null(draft())) d else rbind(d, draft())
    })
    output$pick <- renderUI({
      d <- rows()
      selectInput(session$ns("id"), "Scheda", setNames(d$id, paste0(d$id, " · ", d$name)), isolate(selected()))
    })
    observeEvent(input$id, selected(as.integer(input$id)))
    output$form <- renderUI({
      req(selected()); d <- isolate(rows()); row <- d[d$id == selected(), ]; req(nrow(row) == 1)
      div(class = "form", lapply(names(fields(isolate(src()))), function(k) {
        f <- fields(isolate(src()))[[k]]; nid <- session$ns(k)
        switch(f[[2]],
               text = textInput(nid, f[[1]], row[[k]]),
               num = numericInput(nid, f[[1]], row[[k]]),
               select = selectInput(nid, f[[1]], f[[3]], row[[k]]))
      }))
    })
    observeEvent(input$new, {
      d <- src()[[table]]; row <- d[d$id == selected(), ]
      if (!nrow(row)) return(msg("Salva prima la scheda nuova."))
      row$id <- max(d$id) + 1L; row$name <- paste(row$name, "bis")
      selected(row$id); draft(row)
      msg("Scheda nuova: modificala e premi Salva.")
    })
    observeEvent(input$save, {
      s <- src(); d <- rows(); i <- which(d$id == selected())
      for (k in names(fields(s))) d[[k]][i] <- input[[k]]
      # Le altre righe restano com'erano; una bozza diversa non viene salvata.
      d <- d[d$id %in% c(s[[table]]$id, selected()), ]
      s[[table]] <- d
      problems <- validate_all(s, SPRITES)
      if (length(problems)) return(msg(paste("Non salvato:", paste(problems, collapse = "; "))))
      write(d); draft(NULL); src(s)
      msg("Salvato in data_src. Esporta per vederlo nel gioco.")
    })
    output$msg <- renderText(msg())
    output$table <- renderTable(src()[[table]], digits = 2, na = "")
  })
}

ui <- fluidPage(
  title = "Borgo Lumina · editor", lang = "it",
  tags$head(tags$link(rel = "stylesheet", href = "editor.css")),
  div(class = "top", h1("Borgo Lumina"), actionButton("export", "Valida ed esporta", class = "main"), textOutput("export_msg", inline = TRUE)),
  tabsetPanel(
    id = "tab",
    tabPanel("Gioco", uiOutput("game")),
    tabPanel("Creature", editor_ui("creatures", "creatura")),
    tabPanel("Mosse", editor_ui("moves", "mossa")),
    tabPanel("Mappe",
      div(class = "bar", uiOutput("map_pick"), uiOutput("tile_pick"),
          actionButton("undo", "Annulla tratto"), actionButton("map_save", "Salva mappa", class = "main"), textOutput("map_msg", inline = TRUE)),
      p("Scegli un tile e clicca sulla mappa. I cerchi indicano gli oggetti, la croce lo spawn; le celle velate non sono raggiungibili."),
      plotOutput("map_plot", click = "map_click", height = "640px")),
    tabPanel("Bilanciamento",
      div(class = "bar", numericInput("sim_level", "Livello", 5, 1, 30), numericInput("sim_n", "Scontri per coppia", 100, 10, 2000, 10),
          numericInput("sim_seed", "Seed", 1, 1), actionButton("sim_run", "Simula", class = "main")),
      uiOutput("sim_out")),
    tabPanel("Controlli", uiOutput("problems")))
)

server <- function(input, output, session) {
  src <- reactiveVal(load_source())
  reload <- reactiveVal(0)

  output$game <- renderUI(tags$iframe(src = paste0("game/index.html?dev=", reload()), title = "Anteprima del gioco", class = "game"))

  editor_server("creatures", src, "creatures", creature_fields, save_creatures)
  editor_server("moves", src, "moves", move_fields, save_moves)

  # ---- Esportazione ----
  output$export_msg <- renderText({
    req(input$export)
    isolate(tryCatch({
      export_game_data(src())
      export_fixtures(src())
      v <- build_service_worker()
      reload(reload() + 1)
      paste("Esportato. Versione cache:", v)
    }, error = conditionMessage))
  })
  output$problems <- renderUI({
    p <- validate_all(src(), SPRITES)
    if (length(p)) tagList(h2(length(p), "problemi da correggere"), tags$ul(lapply(p, tags$li)))
    else tagList(h2("Nessun problema"), p("ID, riferimenti, mappe, dialoghi e sprite sono coerenti."))
  })

  # ---- Mappe ----
  map <- reactiveVal(NULL); history <- reactiveVal(list()); map_msg <- reactiveVal("")
  output$map_pick <- renderUI({ m <- isolate(src())$maps; selectInput("map_id", "Mappa", setNames(names(m), vapply(m, `[[`, "", "name"))) })
  output$tile_pick <- renderUI({ t <- isolate(src())$tiles; selectInput("tile", "Tile", setNames(t$char, t$name)) })
  observeEvent(input$map_id, { map(src()$maps[[input$map_id]]); history(list()); map_msg("") })
  observeEvent(input$map_click, {
    req(map(), input$tile)
    x <- floor(input$map_click$x); y <- floor(input$map_click$y)
    if (x < 0 || y < 0 || y >= length(map()$rows) || x >= nchar(map()$rows[[1]])) return()
    history(c(history(), list(map())))
    map(set_tile(map(), x, y, input$tile)); map_msg("Modifiche non salvate")
  })
  observeEvent(input$undo, { h <- history(); if (length(h)) { map(h[[length(h)]]); history(h[-length(h)]) } })
  observeEvent(input$map_save, {
    s <- src(); s$maps[[map()$id]] <- map()
    p <- validate_all(s, SPRITES)
    if (length(p)) return(map_msg(paste("Non salvata:", paste(p, collapse = "; "))))
    save_map(map()); src(s); history(list()); map_msg("Salvata in data_src. Esporta per vederla nel gioco.")
  })
  output$map_msg <- renderText(map_msg())
  output$map_plot <- renderPlot({
    req(map()); t <- src()$tiles; g <- map_ground(map(), t); w <- ncol(g); h <- nrow(g)
    par(mar = c(2, 2, 0, 0))
    plot(NULL, xlim = c(0, w), ylim = c(h, 0), asp = 1, xaxs = "i", yaxs = "i", axes = FALSE, xlab = "", ylab = "")
    cols <- c("#8fbf5a", "#d9c96a", "#e3c68f", "#5d9a45", "#2c6246", "#4a9fc4", "#c79a62", "#d65a45", "#f3e3c3", "#ffd86b", "#a8683f", "#b98652", "#cf9d68", "#7d9c8d", "#ea7d5f", "#3a3048")
    rect(col(g) - 1, row(g), col(g), row(g) - 1, col = cols[match(g, t$id)], border = "#00000022")
    no <- tryCatch(!reachable_cells(map(), t) & t$solid[match(g, t$id)] == 0, error = function(e) g < 0)
    if (any(no)) rect(col(g)[no] - 1, row(g)[no], col(g)[no], row(g)[no] - 1, col = "#00000055", border = NA)
    axis(1, seq_len(w) - 0.5, seq_len(w) - 1, tick = FALSE, line = -1); axis(2, seq_len(h) - 0.5, seq_len(h) - 1, tick = FALSE, line = -1, las = 1)
    o <- map()$objects; ox <- vapply(o, `[[`, 0L, "x") + 0.5; oy <- vapply(o, `[[`, 0L, "y") + 0.5
    points(ox, oy, pch = 21, bg = "#fbf1dc", cex = 2.4)
    text(ox, oy, substr(vapply(o, `[[`, "", "id"), 1, 2), cex = 0.7)
    points(map()$spawn$x + 0.5, map()$spawn$y + 0.5, pch = 4, lwd = 3, cex = 1.6)
  })

  # ---- Bilanciamento ----
  sim <- eventReactive(input$sim_run, {
    validate(need(isTRUE(input$sim_level >= 1 && input$sim_level <= 30 && input$sim_n >= 1 && input$sim_n <= 2000 && !is.na(input$sim_seed)), "Valori non validi"))
    withProgress(message = "Simulazione in corso", simulate_matrix(src(), input$sim_level, input$sim_n, input$sim_seed))
  })
  output$sim_out <- renderUI({
    m <- sim(); names <- src()$creatures$name; b <- balance_summary(m)
    cell <- function(a, d) { r <- m[m$name_a == a & m$name_b == d, ]; tags$td(sprintf("%.0f%%", 100 * r$win_rate), tags$small(sprintf("%.1f turni", r$mean_turns))) }
    tagList(
      h2("Vittorie della creatura in riga"),
      tags$table(class = "matrix", tags$tr(tags$th(), lapply(names, tags$th)), lapply(names, function(a) tags$tr(tags$th(a), lapply(names, function(d) cell(a, d))))),
      h2("Media contro le altre"),
      tags$table(class = "matrix", lapply(seq_len(nrow(b)), function(i) tags$tr(tags$th(b$creatura[i]), tags$td(sprintf("%.0f%%", 100 * b$vittorie[i]), tags$small(sprintf("%.1f turni", b$turni_medi[i])))))))
  })
}

shinyApp(ui, server)
