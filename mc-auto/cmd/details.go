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

// detailsCmd represents the details command
var detailsCmd = &cobra.Command{
	Use:   "details",
	Short: "Get details of a server by ID",
	Long:  ``,
	Run: func(cmd *cobra.Command, args []string) {
		serverID, _ := cmd.Flags().GetInt("server-id")
		insecureFlag, err := cmd.Flags().GetBool("insecure")

		auth_token := config.GetToken()

		result := &config.StandardResponse{}

		url := fmt.Sprintf("https://"+os.Getenv("API_URL")+"servers/%d", serverID)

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
			SetHeader("authorization", "Bearer "+auth_token).
			SetResult(result).
			Get(url)

		if err != nil {
			fmt.Println("Error occurred fetching server details: ", err)
		}
		if resp.StatusCode() != 200 {
			fmt.Println("\nError from API: ", resp.StatusCode(), resp.String()+"\n")
			return
		}
		fmt.Println(result.Status)
	},
}

func init() {
	rootCmd.AddCommand(detailsCmd)
	detailsCmd.Flags().IntP("server-id", "i", 0, "ID of the server")
}
