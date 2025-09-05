package cmd

import (
	"fmt"
	"os"
	"path/filepath"

	"github.com/cogitativejacob/mc-auto/internal/config"
	"github.com/spf13/cobra"
)

// authCmd represents the auth command
var authCmd = &cobra.Command{
	Use:   "auth",
	Short: "Login with your Google account to create a user/token",
	Long:  ``,
	Run: func(cmd *cobra.Command, args []string) {
		aesPath := filepath.Join(config.ConfigPath, "aes.key")
		configJsonPath := filepath.Join(config.ConfigPath, "config.json")

		fileContents, err := os.ReadFile(aesPath)
		if err != nil {
			fmt.Println("Error: ", err)
		}

		fmt.Printf("Visit \n %slogin\n to login then paste your token here:", "https://"+os.Getenv("API_URL"))

		var token string
		fmt.Scan(&token)

		config.SaveEncryptedConfig(config.Config{AuthToken: token}, fileContents, configJsonPath)
		loaded_config, err := config.LoadEncryptedConfig(fileContents, configJsonPath)
		if err != nil {
			fmt.Println("Error: ", err)
		}
		fmt.Println(loaded_config.AuthToken)
	},
}

func init() {
	rootCmd.AddCommand(authCmd)
}
