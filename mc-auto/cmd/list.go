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

// listCmd represents the list command
var listCmd = &cobra.Command{
	Use:   "list",
	Short: "List all servers",
	Long:  ``,
	Run: func(cmd *cobra.Command, args []string) {
		authToken := config.GetToken()
		insecureFlag, err := cmd.Flags().GetBool("insecure")

		result := &struct {
			Servers string `json:"Servers"`
		}{}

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
			SetResult(result).
			Get("https://" + os.Getenv("API_URL") + "servers")
		// fmt.Println("Response: ", resp)
		if err != nil {
			fmt.Println("Error occured listing servers: ", err)
		}
		if resp.StatusCode() != 200 {
			fmt.Println("\nError from API: ", resp.StatusCode(), resp.String()+"\n")
			return
		}
		fmt.Println("\nServers:\n\n" + result.Servers)
	},
}

func init() {
	rootCmd.AddCommand(listCmd)
}
