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

// createCmd represents the create command
var createCmd = &cobra.Command{
	Use:   "create",
	Short: "Create a new server",
	Long: `Use this command to create a new Minecraft server.

You can have a max of 3 servers.

If you do not specify any flags, the default values are:

serverType: "PAPER"
serverModLink: str = "https://www.curseforge.com/minecraft/modpacks/all-the-mods-10/"
serverDifficulty: str = "easy"
serverGamemode: str = "survival"
serverMotd: str = "Hello vro"`,
	Run: func(cmd *cobra.Command, args []string) {
		authToken := config.GetToken()

		serverType, _ := cmd.Flags().GetString("type")
		modLink, _ := cmd.Flags().GetString("mod-link")
		difficulty, _ := cmd.Flags().GetString("difficulty")
		gamemode, _ := cmd.Flags().GetString("gamemode")
		motd, _ := cmd.Flags().GetString("motd")
		insecureFlag, err := cmd.Flags().GetBool("insecure")

		server := struct {
			ServerType       config.ServerType `json:"serverType"`
			ServerModLink    string            `json:"serverModLink"`
			ServerDifficulty string            `json:"serverDifficulty"`
			ServerGamemode   string            `json:"serverGamemode"`
			ServerMotd       string            `json:"serverMotd"`
		}{
			ServerType:       config.ServerType(serverType), // Cast string to ServerType
			ServerModLink:    modLink,
			ServerDifficulty: difficulty,
			ServerGamemode:   gamemode,
			ServerMotd:       motd,
		}

		json_server, err := json.Marshal(server)

		result := &struct {
			DNS      string   `json:"DNS"`
			SFTPPass string   `json:"SFTP Password"`
			RCONPass string   `json:"RCON Password"`
			Warnings []string `json:"Warnings"`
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
			SetBody(json_server).
			SetResult(result).
			Post("https://" + os.Getenv("API_URL") + "servers?deploy=yes")

		if err != nil {
			fmt.Println("Error occurred creating server: ", err)
		}
		if resp.StatusCode() != 200 {
			fmt.Println("\nError from API: ", resp.StatusCode(), resp.String()+"\n")
			return
		}
		//fmt.Println("Response: ", resp)
		fmt.Println("DNS: ", result.DNS)
		fmt.Println("SFTP Password: ", result.SFTPPass)
		fmt.Println("RCON Password: ", result.RCONPass)
		if len(result.Warnings) != 0 {
			for _, warning := range result.Warnings {
				fmt.Println("\nWarnings:\n" + warning + "\n")
			}
		}
	},
}

func init() {
	rootCmd.AddCommand(createCmd)
	createCmd.Flags().StringP("type", "t", "PAPER", "Type of server (CASE SENSITIVE) (eg. PAPER or AUTO_CURSEFORGE)")
	createCmd.Flags().StringP("mod-link", "l", "https://www.curseforge.com/minecraft/modpacks/all-the-mods-10/", "Link to modpack (FULL CURSEFORGE LINK) (eg. https://www.curseforge.com/minecraft/modpacks/all-the-mods-10/)")
	createCmd.Flags().StringP("difficulty", "d", "easy", "Difficulty (eg. peaceful, easy, normal, hard)")
	createCmd.Flags().StringP("gamemode", "g", "survival", "Gamemode (eg. survival, creative)")
	createCmd.Flags().StringP("motd", "m", "Hello vro", "Message of the day")
}
