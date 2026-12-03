args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1L) stop("Usage: Rscript --vanilla environments/restore.R PATH_TO_NEW_LIBRARY")
if (getRversion() != "4.4.1") stop("The candidate environment requires R 4.4.1; do not upgrade silently.")
library_dir <- normalizePath(args[[1]], mustWork = FALSE)
dir.create(library_dir, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(library_dir, .Library))
options(repos = c(CRAN = "https://cloud.r-project.org"))
if (!requireNamespace("remotes", quietly = TRUE, lib.loc=library_dir)) {
  # Bootstrap tooling is deliberately separate from the scientific environment.
  package_file <- tempfile(fileext = ".tar.gz")
  urls <- c("https://cran.r-project.org/src/contrib/remotes_2.5.0.tar.gz",
            "https://cran.r-project.org/src/contrib/Archive/remotes/remotes_2.5.0.tar.gz")
  downloaded <- FALSE
  for (url in urls) {
    downloaded <- tryCatch({ download.file(url, package_file, mode="wb"); TRUE }, error=function(e) FALSE)
    if (downloaded) break
  }
  if (!downloaded) stop("Cannot retrieve pinned remotes 2.5.0 bootstrap package")
  install.packages(package_file, repos=NULL, type="source", lib=library_dir)
}
script_arg <- grep("^--file=", commandArgs(), value = TRUE)[1]
script <- sub("^--file=", "", script_arg)
pins <- read.csv(file.path(dirname(script), "R-candidate-packages.csv"), stringsAsFactors = FALSE)
pins <- pins[is.na(pins$Priority) | pins$Priority != "base", ]
order <- character()
visiting <- character()
visit <- function(name) {
  if (name %in% order || !name %in% pins$Package) return(invisible(NULL))
  if (name %in% visiting) stop("Circular candidate package dependencies: ", name)
  visiting <<- c(visiting, name)
  row <- match(name, pins$Package)
  dependencies <- strsplit(pins$Dependencies[row], ";", fixed=TRUE)[[1]]
  for (dependency in dependencies) visit(dependency)
  visiting <<- setdiff(visiting, name)
  order <<- c(order, name)
}
for (name in pins$Package) visit(name)
for (i in match(order, pins$Package)) {
  name <- pins$Package[i]
  version <- pins$Version[i]
  current <- tryCatch(as.character(packageVersion(name, lib.loc=library_dir)), error = function(e) NA_character_)
  if (!identical(current, version)) {
    remotes::install_version(name, version = version, lib = library_dir,
                             dependencies = FALSE, upgrade = "never")
  }
}
bad <- vapply(seq_len(nrow(pins)), function(i) {
  tryCatch(as.character(packageVersion(pins$Package[i], lib.loc=library_dir)) != pins$Version[i], error = function(e) TRUE)
}, logical(1))
if (any(bad)) stop("Version mismatches: ", paste(pins$Package[bad], collapse = ", "))
writeLines(capture.output(sessionInfo()), file.path(library_dir, "installed-session.txt"))
