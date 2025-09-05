package cmd

import (
	"crypto/tls"
	"fmt"
	"net/http"
	"os"

	"github.com/cogitativejacob/mc-auto/internal/config"
	"github.com/gorilla/websocket"
	"github.com/spf13/cobra"
)

// consoleCmd represents the console command
var consoleCmd = &cobra.Command{
	Use:   "console",
	Short: "View logs on a server by ID",
	Long:  ``,
	Run: func(cmd *cobra.Command, args []string) {
		serverIDFlag, err := cmd.Flags().GetInt("server-id")
		insecureFlag, err := cmd.Flags().GetBool("insecure")
		if err != nil {
			fmt.Println("Please specify server-id with '-i'")
			return
		}

		url := fmt.Sprintf("wss://"+os.Getenv("API_URL")+"ws/logs/%d", serverIDFlag)
		fmt.Println("Dialing: ", url)
		authToken := config.GetToken()
		headers := http.Header{}
		headers.Add("Authorization", "Bearer "+authToken)
		dialer := websocket.DefaultDialer
		if insecureFlag {
			dialer.TLSClientConfig = &tls.Config{InsecureSkipVerify: true}
		}
		conn, _, err := dialer.Dial(url, headers)
		if err != nil {
			fmt.Println("Error occured dialing websocket: ", err)
			// body, err := io.ReadAll(resp.Body)
			// if err != nil {
			// 	fmt.Println("Failed to read response body", err)
			// 	return
			// }
			// fmt.Println("Handshake failed with status:", resp.Status)
			// fmt.Println("Response body:", string(body))
			return
		}
		defer conn.Close()

		for {
			_, msg, err := conn.ReadMessage()
			if err != nil {
				fmt.Println("Error occurred reading message: ", err)
			}
			fmt.Println(string(msg))
		}

	},
}

func init() {
	actionsCmd.AddCommand(consoleCmd)
	consoleCmd.Flags().IntP("server-id", "i", 0, "Specify the ServerID to view console logs (use 'mc-auto list' to get Server IDs)")
}
