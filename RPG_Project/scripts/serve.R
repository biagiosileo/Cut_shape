# Prova la PWA come sito statico:  Rscript scripts/serve.R  ->  http://localhost:8080
httpuv::runStaticServer("game", host = "127.0.0.1", port = 8080, browse = interactive())
