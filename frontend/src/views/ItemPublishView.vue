<template>
  <div class="publish-container">
    <div class="publish-hero">
      <p class="hero-kicker">拾到物品 · 交给我们守护</p>
      <h1>发布招领</h1>
      <p class="hero-desc">你只管填「捡到了什么」。送到点位后，防伪问题和审核都由点位负责。</p>
    </div>

    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-position="top"
      class="publish-form"
    >
      <section class="form-section">
        <h2 class="section-title">物品信息</h2>
        <el-form-item label="一句话说明" prop="title">
          <el-input v-model="form.title" placeholder="例如：黑色雨伞一把，伞柄有磨损" maxlength="100" show-word-limit />
        </el-form-item>
        <el-form-item label="物品分类（选填）" prop="category">
          <el-select v-model="form.category" placeholder="不选就归入「其他」" clearable style="width: 100%">
            <el-option v-for="c in ITEM_CATEGORIES" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <div class="form-row">
          <el-form-item label="拾取地点" prop="foundLocation" class="row-item">
            <el-input v-model="form.foundLocation" placeholder="你在哪里捡到的，例如：图书馆三楼自习区" maxlength="100" />
          </el-form-item>
          <el-form-item label="拾取日期" prop="foundTimeDate" class="row-item">
            <el-date-picker
              v-model="form.foundTimeDate"
              type="date"
              placeholder="哪天捡到的"
              style="width: 100%"
              value-format="YYYY-MM-DD"
              :disabled-date="disableFutureDate"
            />
          </el-form-item>
        </div>
        <div class="form-row">
          <el-form-item label="时间精度" prop="foundTimePrecision" class="row-item">
            <el-select v-model="form.foundTimePrecision" style="width: 100%" @change="handlePrecisionChange">
              <el-option
                v-for="opt in FOUND_TIME_PRECISION_OPTIONS"
                :key="opt.value"
                :label="opt.label"
                :value="opt.value"
              />
            </el-select>
          </el-form-item>
          <el-form-item v-if="form.foundTimePrecision === 0" label="具体时间" prop="foundTimeClock" class="row-item">
            <el-time-picker
              v-model="form.foundTimeClock"
              placeholder="选择时间"
              style="width: 100%"
              value-format="HH:mm:ss"
            />
          </el-form-item>
        </div>
        <el-form-item label="时间描述（选填）">
          <el-input
            v-model="form.foundTimeText"
            maxlength="60"
            show-word-limit
            placeholder="记不清具体时间就写个大概，例如：周三傍晚左右、午休时间"
          />
          <div class="field-tip standalone">
            拾取时间允许模糊：只选「哪天」或「上午／下午／傍晚／晚上」即可，不必精确到分秒。失主核对时看的是物品特征，不是精确时分。
          </div>
        </el-form-item>
        <el-form-item label="物品图片" prop="images">
          <div class="upload-area">
            <el-upload
              v-model:file-list="form.images"
              :auto-upload="false"
              list-type="picture-card"
              accept="image/jpeg,image/png,image/gif"
              :on-change="handleFileChange"
              :on-remove="handleFileRemove"
              :limit="4"
              :on-exceed="handleExceed"
            >
              <el-icon><Plus /></el-icon>
            </el-upload>
            <div class="upload-tip">必传，最多 4 张，每张不超过 10MB，jpg/png/gif</div>
          </div>
        </el-form-item>
        <el-form-item label="易腐品">
          <el-switch v-model="form.perishable" :active-value="1" :inactive-value="0" />
          <span class="field-tip">饮料、食品等，会提示尽快送到点位</span>
        </el-form-item>
      </section>

      <section class="form-section">
        <h2 class="section-title">送到哪个点位</h2>
        <el-form-item label="投放点" prop="dropPointId">
          <el-select v-model="form.dropPointId" placeholder="顺路放到哪个站点" style="width: 100%">
            <el-option
              v-for="dp in dropPoints"
              :key="dp.id"
              :label="`${dp.name}（${dp.location}）`"
              :value="dp.id"
            />
          </el-select>
          <div class="field-tip standalone">走到点位交给负责人（或放进投放箱）就算完成，不用再填别的。</div>
        </el-form-item>
        <div class="submit-bar">
          <el-button type="primary" size="large" :loading="submitting" @click="handleSubmit">发布并送去点位</el-button>
          <el-button size="large" @click="$router.back()">取消</el-button>
          <p class="submit-note">提交后是「待入库」，点位核对在架、出好防伪问题才公开；入库后你得 +1 分。</p>
        </div>
      </section>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules, UploadFile, UploadUserFile } from 'element-plus'
import { foundItemApi, uploadApi, dropPointApi } from '@/api'
import { ITEM_CATEGORIES } from '@/types'
import type { DropPoint } from '@/types'
import { FOUND_TIME_PRECISION_OPTIONS, PRECISION_PLACEHOLDER_HOUR } from '@/utils/foundTime'

const router = useRouter()
const formRef = ref<FormInstance>()
const submitting = ref(false)
const dropPoints = ref<DropPoint[]>([])

onMounted(async () => {
  try {
    const res = await dropPointApi.list()
    dropPoints.value = res.data.filter((dp) => dp.status === 1)
  } catch (error) {
    console.error('加载投放点失败:', error)
  }
})

const form = reactive({
  title: '',
  category: '',
  foundLocation: '',
  dropPointId: undefined as number | undefined,
  foundTimeDate: '',
  foundTimePrecision: 1,
  foundTimeClock: '',
  foundTimeText: '',
  images: [] as UploadUserFile[],
  perishable: 0
})

/** 不允许选未来日期：还没捡到的东西不能发布 */
const disableFutureDate = (date: Date) => {
  const today = new Date()
  today.setHours(23, 59, 59, 999)
  return date.getTime() > today.getTime()
}

/** 从「精确到分钟」切回模糊档时清掉具体时间，避免带着旧值提交 */
const handlePrecisionChange = () => {
  if (form.foundTimePrecision !== 1 && form.foundTimePrecision !== 0) {
    form.foundTimeClock = ''
  }
  formRef.value?.validateField('foundTimeClock')
}

const rules: FormRules = {
  title: [{ required: true, message: '请输入一句话说明', trigger: 'blur' }],
  foundLocation: [{ required: true, message: '请输入拾取地点', trigger: 'blur' }],
  dropPointId: [{ required: true, message: '请选择投放点', trigger: 'change' }],
  foundTimeDate: [{ required: true, message: '请选择拾取日期', trigger: 'change' }],
  foundTimeClock: [
    {
      validator: (_rule: unknown, _value: unknown, callback: (error?: Error) => void) => {
        if (form.foundTimePrecision === 0 && !form.foundTimeClock) callback(new Error('请选择具体时间'))
        else callback()
      },
      trigger: 'change'
    }
  ],
  images: [
    {
      required: true,
      validator: (_rule: unknown, _value: unknown, callback: (error?: Error) => void) => {
        if (form.images.length === 0) callback(new Error('请至少上传 1 张物品图片'))
        else callback()
      },
      trigger: 'change'
    }
  ],
  // 防伪问题/参考答案由点位入库时填，拾获者这里不再出现
}

const handleExceed = () => {
  ElMessage.warning('最多上传 4 张图片')
}

const handleFileChange = (file: UploadFile) => {
  const isValidType = ['image/jpeg', 'image/png', 'image/gif'].includes(file.raw?.type || '')
  if (!isValidType) {
    ElMessage.error('仅支持 jpg/png/gif 格式')
    form.images = form.images.filter((f) => f.uid !== file.uid)
    return
  }
  if ((file.raw?.size || 0) > 10 * 1024 * 1024) {
    ElMessage.error('图片不能超过 10MB')
    form.images = form.images.filter((f) => f.uid !== file.uid)
  }
  formRef.value?.validateField('images')
}

const handleFileRemove = () => {
  formRef.value?.validateField('images')
}

const uploadImages = async (): Promise<string[]> => {
  const urls: string[] = []
  for (const file of form.images) {
    if (file.raw) {
      const res = await uploadApi.uploadImage(file.raw)
      urls.push(res.data)
    }
  }
  return urls
}

/** 组装后端 found_time：模糊档位只填占位时刻，真实精度靠 foundTimePrecision 表达 */
const buildFoundTime = (): string => {
  if (form.foundTimePrecision === 0) {
    return `${form.foundTimeDate}T${form.foundTimeClock || '00:00:00'}`
  }
  const hour = PRECISION_PLACEHOLDER_HOUR[form.foundTimePrecision] ?? 0
  return `${form.foundTimeDate}T${String(hour).padStart(2, '0')}:00:00`
}

const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const images = await uploadImages()
    await foundItemApi.publish({
      title: form.title,
      category: form.category || undefined,
      foundLocation: form.foundLocation,
      dropPointId: form.dropPointId!,
      foundTime: buildFoundTime(),
      foundTimePrecision: form.foundTimePrecision,
      foundTimeText: form.foundTimeText || undefined,
      images: images.length > 0 ? images : undefined,
      perishable: form.perishable
    })
    ElMessage.success('已发布，请把东西送到点位；点位入库核验后招领才会公开')
    router.push('/items')
  } catch (error) {
    console.error('发布失败:', error)
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.publish-container {
  max-width: 860px;
  margin: 0 auto;
}

.publish-hero { margin: 4px 0 22px; }
.hero-kicker { color: #39805e; font-size: 13px; font-weight: 550; }
.publish-hero h1 { margin: 8px 0 0; color: #26332f; font-size: 27px; font-weight: 650; }
.hero-desc { margin-top: 8px; color: #7d8a83; font-size: 13px; line-height: 1.7; }

.publish-form { display: flex; flex-direction: column; gap: 18px; }
.form-section { padding: 26px clamp(18px, 3vw, 30px) 28px; background: #fff; border: 1px solid #e2e9e4; }
.section-title { margin: 0 0 18px; padding-bottom: 12px; border-bottom: 1px solid #e6ece8; color: #26332f; font-size: 17px; font-weight: 650; }

.form-row { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 18px; }
.row-item { min-width: 0; }

.upload-area { width: 100%; }
.upload-area :deep(.el-upload--picture-card) { width: 96px; height: 96px; border-radius: 4px; }
.upload-area :deep(.el-upload-list--picture-card .el-upload-list__item) { width: 96px; height: 96px; border-radius: 4px; }
.upload-tip { color: #909399; font-size: 12px; margin-top: 4px; }

.field-tip { color: #909399; font-size: 12px; margin-left: 10px; }
.field-tip.standalone { display: block; margin: 4px 0 0; }
.locker-row { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: 10px; }

.submit-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; padding-top: 4px; }
.submit-note { flex-basis: 100%; margin: 0; color: #8a968f; font-size: 12px; }

@media (max-width: 640px) {
  .publish-hero h1 { font-size: 23px; }
  .form-section { padding: 20px 16px 22px; }
  .form-row { grid-template-columns: 1fr; }
}
</style>
