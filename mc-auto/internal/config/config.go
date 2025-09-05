package config

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
)

func SaveEncryptedConfig(cfg Config, key []byte, filePath string) error {
	// Marshal config to JSON
	jsonData, err := json.Marshal(cfg)
	if err != nil {
		return err
	}

	// Encrypt
	encrypted, err := Encrypt(jsonData, key)
	if err != nil {
		return err
	}

	// Write to file
	return os.WriteFile(filePath, encrypted, 0600)
}

func LoadEncryptedConfig(key []byte, filePath string) (Config, error) {
	var cfg Config

	// Read encrypted data
	data, err := os.ReadFile(filePath)
	if err != nil {
		return cfg, err
	}

	// Decrypt
	decrypted, err := Decrypt(data, key)
	if err != nil {
		return cfg, err
	}

	// Unmarshal
	err = json.Unmarshal(decrypted, &cfg)
	return cfg, err
}
func Encrypt(plaintext []byte, key []byte) ([]byte, error) {
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}

	aesGCM, err := cipher.NewGCM(block)
	if err != nil {
		return nil, err
	}

	nonce := make([]byte, aesGCM.NonceSize())
	if _, err = rand.Read(nonce); err != nil {
		return nil, err
	}

	ciphertext := aesGCM.Seal(nonce, nonce, plaintext, nil)
	return ciphertext, nil
}

func Decrypt(ciphertext []byte, key []byte) ([]byte, error) {
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}

	aesGCM, err := cipher.NewGCM(block)
	if err != nil {
		return nil, err
	}

	nonceSize := aesGCM.NonceSize()
	nonce, ciphertext := ciphertext[:nonceSize], ciphertext[nonceSize:]

	return aesGCM.Open(nil, nonce, ciphertext, nil)
}

func GetToken() string {
	aesPath := filepath.Join(ConfigPath, "aes.key")
	configJsonPath := filepath.Join(ConfigPath, "config.json")

	key, err := os.ReadFile(aesPath)
	if err != nil {
		fmt.Println("Error reading AES key: ", err)
	}

	config, err := LoadEncryptedConfig(key, configJsonPath)
	if err != nil {
		fmt.Println("Error loading encrypted config: ", err)
	}

	return config.AuthToken
}
