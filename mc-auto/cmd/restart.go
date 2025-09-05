package cmd

import (
	"crypto/tls"
	"fmt"
	"net/http"
	"os"

	"github.com/cogitativejacob/mc-auto/internal/config"
	"github.com/go-resty/resty/v2"
	"github.com/spf13/cobra"
)

// restartCmd represents the restart command
var restartCmd = &cobra.Command{
	Use:   "restart",
	Short: "Restart a server by ID",
	Long:  ``,
	Run: func(cmd *cobra.Command, args []string) {
		authToken := config.GetToken()
		serverID, _ := cmd.Flags().GetInt("server-id")
		insecureFlag, err := cmd.Flags().GetBool("insecure")

		result := &struct {
			Status   string `json:"Status"`
			Warnings string `json:"Warnings"`
		}{}

		url := fmt.Sprintf("https://"+os.Getenv("API_URL")+"servers/%d/restart", serverID)

		tr := &http.Transport{
			TLSClientConfig: &tls.Config{InsecureSkipVerify: false},
		}
		if insecureFlag {
			tr = &http.Transport{
				TLSClientConfig: &tls.Config{InsecureSkipVerify: true},
			}
		}

		client := resty.New()
		client.SetTransport(tr)
		resp, err := client.R().
			SetHeader("Content-Type", "application/json").
			SetHeader("authorization", "Bearer "+authToken).
			SetResult(result). // or SetResult(&AuthSuccess{}).
			Post(url)
		// fmt.Println("Response: ", resp)
		if err != nil {
			fmt.Println("Error sending request: ", err)
		}
		if resp.StatusCode() != 200 {
			fmt.Println("\nError from API: ", resp.StatusCode(), resp.String()+"\n")
			return
		}
		fmt.Println("\nStatus:\n" + result.Status + "\n")
		if len(result.Warnings) != 0 {
			fmt.Println("Warnings: ", result.Warnings)
		}
	},
}

func init() {
	actionsCmd.AddCommand(restartCmd)
	restartCmd.Flags().IntP("server-id", "i", 0, "Specify the ServerID to restart (use 'mc-auto list' to get Server IDs)")
}
