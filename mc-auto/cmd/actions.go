package cmd

import (
	"fmt"

	"github.com/spf13/cobra"
)

// actionsCmd represents the actions command
var actionsCmd = &cobra.Command{
	Use:   "actions",
	Short: "Wrapper/Organizer for subcommands that perform actions on servers",
	Long:  ``,
	Run: func(cmd *cobra.Command, args []string) {
		fmt.Println("Use actions -h to see possible commands")
	},
}

func init() {
	rootCmd.AddCommand(actionsCmd)
}
