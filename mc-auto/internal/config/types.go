package config

type StandardResponse struct {
	Status   string   `json:"Status"`
	Warnings []string `json:"Warnings"`
}

type ServerType string

const (
	PAPER           ServerType = "PAPER"
	AUTO_CURSEFORGE ServerType = "AUTO_CURSEFORGE"
)

type Config struct {
	AuthToken string `json:"auth_token"`
}
