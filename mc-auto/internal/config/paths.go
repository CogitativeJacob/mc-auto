package config

import (
	"crypto/rand"
	"fmt"
	"os"
	"path/filepath"

	"github.com/adrg/xdg"
)

var ConfigPath = filepath.Join(xdg.ConfigHome, "mc-auto")

func generateSecureRandomBytes(length int) ([]byte, error) {
	b := make([]byte, length)
	_, err := rand.Read(b) // Read cryptographically secure random bytes
	if err != nil {
		return []byte{}, err
	}
	return b, nil
}

func InitPaths() {
	_, err := os.Stat(ConfigPath)
	if err == nil {
		//fmt.Println("Path exists")
	}
	if os.IsNotExist(err) {
		fmt.Println("Config path does not exist")
		fmt.Println("Creating config path")
		err := os.Mkdir(ConfigPath, 0700)
		if err != nil {
			fmt.Println("Error occured creating config path", err)
		}
	}

	aesPath := filepath.Join(ConfigPath, "aes.key")
	_, err = os.Stat(aesPath)
	if err == nil {
		//fmt.Println("AES key exists")
	}
	if os.IsNotExist(err) {
		fmt.Println("AES key does not exist")
		fmt.Println("Creating AES key")
		randomByte, err := generateSecureRandomBytes(16)
		if err != nil {
			fmt.Println("Error generating secure random string:", err)
			return
		}
		err = os.WriteFile(aesPath, randomByte, 0600)
		if err != nil {
			fmt.Println("Error writing aes.key file:", err)
			return
		}
	}

	configJsonPath := filepath.Join(ConfigPath, "config.json")
	_, err = os.Stat(configJsonPath)
	if err == nil {
		//fmt.Println("Config JSON exists")
	}
	if os.IsNotExist(err) {
		fmt.Println("Config JSON does not exist")
		fmt.Println("Creating Config JSON")
		_, err := os.Create(configJsonPath)
		if err != nil {
			fmt.Println("Error occured creating config.json", err)
		}
	}
}
