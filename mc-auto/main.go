package main

import (
	"github.com/cogitativejacob/mc-auto/cmd"
	"github.com/cogitativejacob/mc-auto/internal/config"
)

func main() {
	config.InitPaths()
	cmd.Execute()
}
