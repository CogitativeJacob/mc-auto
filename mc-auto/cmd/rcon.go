package cmd

import (
	"crypto/tls"
	"encoding/json"
	"fmt"
	"net/http"
	"os"

	"github.com/cogitativejacob/mc-auto/internal/config"
	"github.com/go-resty/resty/v2"
	"github.com/spf13/cobra"
)

// rconCmd represents the rcon command
var rconCmd = &cobra.Command{
	Use:   "rcon",
	Short: "Send RCON commands to a server by ID",
	Long:  ``,
	Run: func(cmd *cobra.Command, args []string) {
		auth_token := config.GetToken()
		serverIDFlag, _ := cmd.Flags().GetInt("server-id")
		commandFlag, _ := cmd.Flags().GetString("command")
		passwordFlag, _ := cmd.Flags().GetString("password")
		insecureFlag, err := cmd.Flags().GetBool("insecure")

		request := struct {
			Command      string `json:"command"`
			RconPassword string `json:"rcon_password"`
		}{
			Command:      commandFlag,
			RconPassword: passwordFlag,
		}

		json_rcon_request, err := json.Marshal(request)

		result := &struct {
			Response string `json:"Response"`
		}{}

		url := fmt.Sprintf("https://"+os.Getenv("API_URL")+"servers/%d/rcon", serverIDFlag)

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
			SetBody(json_rcon_request).
			SetResult(result).
			Post(url)

		if err != nil {
			fmt.Println("Error occurred creating server: ", err)
		}
		if resp.StatusCode() != 200 {
			fmt.Println("\nError from API: ", resp.StatusCode(), resp.String()+"\n", result.Response)
			return
		}
		fmt.Println("RCON Response: ", result.Response)
	},
}

func init() {
	actionsCmd.AddCommand(rconCmd)
	rconCmd.Flags().IntP("server-id", "i", 0, "ID of the server to send a command")
	rconCmd.Flags().StringP("command", "c", "", "Command to send to server")
	rconCmd.Flags().StringP("password", "p", "", "RCON Password for server")
}
