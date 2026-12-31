import { Button, Image, Input, Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'
import { useEffect, useState } from 'react'

import Mascot from './Mascot'
import { resolveAssetUrl, updateProfile, uploadAvatar } from '../services/api'
import type { UserProfile } from '../types/api'
import './ProfileSheet.scss'

interface ProfileSheetProps {
  user: UserProfile
  onClose: () => void
  onSaved: (user: UserProfile) => void
}

export default function ProfileSheet({ user, onClose, onSaved }: ProfileSheetProps) {
  const isWeb = Taro.getEnv() === Taro.ENV_TYPE.WEB
  const [nickname, setNickname] = useState(user.nickname)
  const [avatarPreview, setAvatarPreview] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    Taro.hideTabBar({ animation: false }).catch(() => {})
    return () => {
      Taro.showTabBar({ animation: false }).catch(() => {})
    }
  }, [])

  const chooseAvatar = (event: { detail?: { avatarUrl?: string } }) => {
    const url = event.detail?.avatarUrl
    if (url) {
      setAvatarPreview(url)
      setError('')
    }
  }

  const chooseAvatarOnWeb = async () => {
    if (!isWeb) return
    try {
      const result = await Taro.chooseImage({
        count: 1,
        sizeType: ['compressed'],
        sourceType: ['album', 'camera']
      })
      const filePath = result.tempFilePaths?.[0]
      if (filePath) {
        setAvatarPreview(filePath)
        setError('')
      }
    } catch {
      // 用户在系统文件选择器中取消，不提示错误
    }
  }

  const save = async () => {
    if (saving) return
    const trimmed = nickname.trim()
    if (!trimmed) {
      setError('昵称不能为空')
      return
    }
    if (trimmed.length > 20) {
      setError('昵称最多 20 个字')
      return
    }
    setSaving(true)
    setError('')
    try {
      let avatarUrl = user.avatarUrl
      if (avatarPreview && avatarPreview !== user.avatarUrl) {
        const uploaded = await uploadAvatar(avatarPreview)
        avatarUrl = uploaded.avatarUrl
      }
      const saved = await updateProfile({ nickname: trimmed, avatarUrl })
      onSaved(saved.user)
      Taro.showToast({ title: '已保存', icon: 'success' })
      onClose()
    } catch (e) {
      setError((e as Error).message || '保存失败，请重试')
    } finally {
      setSaving(false)
    }
  }

  const previewUrl = avatarPreview || user.avatarUrl

  return (
    <View className="profile-layer">
      <View className="profile-mask" onClick={onClose} />
      <View className="profile-sheet">
        <View className="sheet__grab" />
        <View className="profile-head">
          <View className="grow">
            <View className="h2">设置头像昵称</View>
            <Text className="small muted">头像和昵称由你主动选择或填写</Text>
          </View>
        </View>

        <View className="profile-avatar-row">
          <View className="avatar profile-avatar">
            {previewUrl ? (
              <Image
                className="avatar__img"
                src={resolveAssetUrl(previewUrl)}
                mode="aspectFill"
                onError={() => Taro.showToast({ title: '头像加载失败，请重新选择', icon: 'none' })}
              />
            ) : (
              <Mascot cast="dan" mood="idle" size="xs" />
            )}
          </View>
          <View className="grow profile-avatar-actions">
            <Button
              className="btn btn--sm btn--block"
              openType="chooseAvatar"
              onChooseAvatar={chooseAvatar}
              onClick={chooseAvatarOnWeb}
            >
              选择头像
            </Button>
            <Text className="tiny muted">可选择微信头像或相册中的图片</Text>
          </View>
        </View>

        <View className="profile-field">
          <Text className="lbl">昵称</Text>
          <Input
            className="profile-input"
            value={nickname}
            type={isWeb ? 'text' : 'nickname'}
            maxlength={20}
            placeholder="填写昵称"
            onInput={(event) => setNickname(event.detail.value)}
            onBlur={(event) => setNickname(event.detail.value)}
          />
        </View>

        {error ? <Text className="profile-error small">{error}</Text> : null}

        <View className="grid2">
          <Button className="btn btn--sm" onClick={onClose}>
            取消
          </Button>
          <Button
            className={`btn btn--sm btn--primary${saving ? ' btn--disabled' : ''}`}
            disabled={saving}
            loading={saving}
            onClick={save}
          >
            {saving ? '保存中…' : '保存'}
          </Button>
        </View>
      </View>
    </View>
  )
}
