import {useCurrentFrame, interpolate} from 'remotion';
import {Img} from 'remotion';

export const JoyfulOpening: React.FC = () => {
  const frame = useCurrentFrame();
  
  // Scene timing - 5 seconds at 30fps = 150 frames
  const sceneDuration = 150;
  
  // Fade in transition for first 30 frames
  const fadeIn = interpolate(frame, [0, 30], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp'
  });
  
  // Fade out transition for last 30 frames
  const fadeOut = interpolate(frame, [sceneDuration - 30, sceneDuration], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp'
  });
  
  // Combined opacity for entire scene
  const opacity = fadeIn * fadeOut;
  
  return (
    <div style={{
      width: '100%',
      height: '100%',
      position: 'relative',
      opacity: opacity
    }}>
      <Img 
        src="img_10_candid_laugh" 
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover'
        }}
      />
      
      <div style={{
        position: 'absolute',
        bottom: 80, 
        width: '100%', 
        textAlign: 'center', 
        color: 'white', 
        fontSize: 48,
        opacity: opacity
      }}>
        Joy unfolding
      </div>
    </div>
  );
};