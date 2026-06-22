package com.noone.wallet.presentation.onboarding

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.noone.wallet.domain.usecase.wallet.CreateWalletUseCase
import com.noone.wallet.domain.usecase.wallet.ImportWalletUseCase
import com.noone.wallet.domain.repository.PreferencesRepository
import com.noone.wallet.util.Result
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import javax.inject.Inject

data class OnboardingUiState(
    val isLoading: Boolean = false,
    val error: String? = null,
    val success: Boolean = false,
)

@HiltViewModel
class OnboardingViewModel @Inject constructor(
    private val createWalletUseCase: CreateWalletUseCase,
    private val importWalletUseCase: ImportWalletUseCase,
    private val preferencesRepository: PreferencesRepository,
) : ViewModel() {

    private val _uiState = MutableStateFlow(OnboardingUiState())
    val uiState: StateFlow<OnboardingUiState> = _uiState.asStateFlow()

    fun createWallet(name: String, password: String, confirmPassword: String) {
        if (password != confirmPassword) {
            _uiState.update { it.copy(error = "Passwords do not match.") }
            return
        }
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, error = null) }
            when (val result = createWalletUseCase(name, password)) {
                is Result.Success -> {
                    preferencesRepository.setWalletCreated(true)
                    _uiState.update { it.copy(isLoading = false, success = true) }
                }
                is Result.Error -> _uiState.update {
                    it.copy(isLoading = false, error = result.message ?: "Failed to create wallet.")
                }
                is Result.Loading -> Unit
            }
        }
    }

    fun importWallet(seedPhrase: String, password: String, confirmPassword: String) {
        if (password != confirmPassword) {
            _uiState.update { it.copy(error = "Passwords do not match.") }
            return
        }
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, error = null) }
            when (val result = importWalletUseCase(seedPhrase, password)) {
                is Result.Success -> {
                    preferencesRepository.setWalletCreated(true)
                    _uiState.update { it.copy(isLoading = false, success = true) }
                }
                is Result.Error -> _uiState.update {
                    it.copy(isLoading = false, error = result.message ?: "Failed to import wallet.")
                }
                is Result.Loading -> Unit
            }
        }
    }

    fun clearError() {
        _uiState.update { it.copy(error = null) }
    }
}
