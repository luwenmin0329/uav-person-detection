<template>
  <el-dialog v-model="visible" width="auto" :show-close="true" class="img-preview">
    <img v-if="src" :src="src" alt="截图" class="preview-img" />
  </el-dialog>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  src: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})
</script>

<style scoped>
.preview-img {
  max-width: 80vw;
  max-height: 80vh;
  border-radius: 10px;
  display: block;
}
</style>
