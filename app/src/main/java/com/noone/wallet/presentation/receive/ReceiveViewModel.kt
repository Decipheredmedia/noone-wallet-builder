package com.noone.wallet.presentation.receive

import android.graphics.Bitmap
import android.graphics.Color
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.zxing.BarcodeFormat
import com.google.zxing.EncodeHintType
import com.google.zxing.qrcode.QRCodeWriter
import com.noone.wallet.presentation.navigation.Screen
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ReceiveUiState(
    val address: String = "",
    val qrBitmap: Bitmap? = null,
    val isLoading: Boolean = true,
)

@HiltViewModel
class ReceiveViewModel @Inject constructor(
    savedStateHandle: SavedStateHandle,
) : ViewModel() {

    private val address: String = savedStateHandle[Screen.Args.ADDRESS] ?: ""

    private val _uiState = MutableStateFlow(ReceiveUiState(address = address))
    val uiState: StateFlow<ReceiveUiState> = _uiState.asStateFlow()

    init {
        generateQrCode()
    }

    private fun generateQrCode() {
        if (address.isBlank()) {
            _uiState.value = ReceiveUiState(address = "", isLoading = false)
            return
        }
        viewModelScope.launch(Dispatchers.Default) {
            try {
                val hints = mapOf(EncodeHintType.MARGIN to 1)
                val writer = QRCodeWriter()
                val bitMatrix = writer.encode(address, BarcodeFormat.QR_CODE, 512, 512, hints)
                val bmp = Bitmap.createBitmap(512, 512, Bitmap.Config.RGB_565)
                for (x in 0 until 512) {
                    for (y in 0 until 512) {
                        bmp.setPixel(x, y, if (bitMatrix[x, y]) Color.BLACK else Color.WHITE)
                    }
                }
                _uiState.value = ReceiveUiState(address = address, qrBitmap = bmp, isLoading = false)
            } catch (e: Exception) {
                _uiState.value = ReceiveUiState(address = address, isLoading = false)
            }
        }
    }
}
