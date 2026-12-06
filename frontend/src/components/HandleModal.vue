<template>
  <el-dialog v-model="visible" title="告警处置" width="420px" @closed="resetForm">
    <el-form>
      <el-form-item label="处置人">
        <el-input v-model="handler" placeholder="姓名" />
      </el-form-item>
      <el-form-item label="处置备注">
        <el-input v-model="note" type="textarea" :rows="3" placeholder="处置情况说明" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="onSubmit">提交处置</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  alarmId: { type: [String, Number], default: null },
})
const emit = defineEmits(['update:modelValue', 'submit'])

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const handler = ref('')
const note = ref('')
const submitting = ref(false)

function resetForm() {
  handler.value = ''
  note.value = ''
  submitting.value = false
}

function onSubmit() {
  if (!handler.value.trim()) {
    ElMessage.warning('请填写处置人')
    return
  }
  submitting.value = true
  emit('submit', { handler: handler.value.trim(), handle_note: note.value.trim() })
}
</script>
